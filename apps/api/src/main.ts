import 'reflect-metadata';
import { BadRequestException, Body, Controller, Get, HttpException, Injectable, Module, Param, Post, Query, Req, Res, UnauthorizedException } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import { WebSocketGateway, WebSocketServer, OnGatewayConnection } from '@nestjs/websockets';
import { Server, Socket } from 'socket.io';
import { Request, Response } from 'express';
import express from 'express';
import cookieParser from 'cookie-parser';
import { Pool } from 'pg';
import { drizzle } from 'drizzle-orm/node-postgres';
import { sql } from 'drizzle-orm';
import Redis from 'ioredis';
import { z, ZodError } from 'zod';
import { codeHash, hashToken, newCode, newToken, normalizePhone, safeEqual } from './core';
import { issueVerification, lockVerification } from './verification';
import { attachmentHash, identifyAttachment, MAX_ATTACHMENT_BYTES } from './attachments';
import { answerFromCandidates, embedTexts, RetrievedCandidate, summarizeConversationHistory, vectorLiteral } from './retrieval';

const origin = process.env.WEB_ORIGIN || 'http://localhost:3000';
const secret = process.env.OTP_SECRET;
if (!secret || secret.length < 24) throw new Error('OTP_SECRET must be at least 24 characters');
if (process.env.NODE_ENV === 'production') throw new Error('The development OTP provider must not run in production');
const otpSecret: string = secret;
const pool = new Pool({ connectionString: process.env.DATABASE_URL || 'postgres://app:local_password@localhost:5432/messaging', max: 10 });
const db = drizzle(pool);
const redis = new Redis(process.env.REDIS_URL || 'redis://localhost:6379', { maxRetriesPerRequest: 1 });
let redisUnavailable = false;
redis.on('error', () => { if (!redisUnavailable) console.error(JSON.stringify({event:'redis_unavailable'})); redisUnavailable = true; });
redis.on('ready', () => { if (redisUnavailable) console.log(JSON.stringify({event:'redis_recovered'})); redisUnavailable = false; });
const uuid = z.string().uuid();
const phoneInput = z.string().min(5).max(30);
const purposeInput = z.enum(['register', 'signin']);
function phone(value: string) { try { return normalizePhone(value); } catch { throw new BadRequestException('Enter a valid international phone number beginning with +.'); } }
function parse<T>(schema: z.ZodType<T>, value: unknown): T { try { return schema.parse(value); } catch (e) { if (e instanceof ZodError) throw new BadRequestException('Invalid request.'); throw e; } }
async function limit(key: string, count: number, seconds: number) {
  let result;
  try { result = await redis.multi().incr(key).expire(key, seconds, 'NX').exec(); }
  catch { throw new HttpException('Rate limiter unavailable.', 503); }
  if (!result || result.some(([err]) => err)) throw new HttpException('Rate limiter unavailable.', 503);
  if (Number(result[0][1]) > count) throw new HttpException('Too many attempts. Try again later.', 429);
}

@Injectable()
class Store {
  async user(token?: string) {
    if (!token) throw new UnauthorizedException();
    const result = await pool.query('SELECT u.id,u.display_name FROM auth_sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=$1 AND s.revoked_at IS NULL AND s.expires_at>now()', [hashToken(token)]);
    if (!result.rows[0]) throw new UnauthorizedException();
    return result.rows[0] as {id:string;display_name:string};
  }
  async member(userId: string, conversationId: string) {
    const r = await pool.query('SELECT 1 FROM conversation_members WHERE user_id=$1 AND conversation_id=$2', [userId, conversationId]);
    if (!r.rowCount) throw new HttpException('Conversation unavailable.', 404);
  }
}

@WebSocketGateway({ cors: { origin, credentials: true } })
class Events implements OnGatewayConnection {
  @WebSocketServer() server!: Server;
  constructor(private readonly store: Store) {}
  async handleConnection(client: Socket) {
    try {
      if (client.handshake.headers.origin !== origin) throw new Error('Invalid origin');
      const cookies = Object.fromEntries((client.handshake.headers.cookie || '').split(';').map(x => x.trim().split('=')));
      const user = await this.store.user(cookies.session);
      client.join(`user:${user.id}`);
    } catch { client.disconnect(true); }
  }
  async changed(conversation: string) {
    const r = await pool.query('SELECT user_id FROM conversation_members WHERE conversation_id=$1', [conversation]);
    for (const row of r.rows) this.server.to(`user:${row.user_id}`).emit('conversation:changed', {conversation_id: conversation});
  }
}

@Controller('api')
class Api {
  constructor(private readonly store: Store, private readonly events: Events) {}
  @Get('health') async health() { await db.execute(sql`SELECT 1`); await redis.ping(); return {status:'ok'}; }

  @Post('auth/request-code') async requestCode(@Body() input: unknown, @Req() req: Request) {
    const data = parse(z.object({phone:phoneInput,purpose:purposeInput}), input); const number = phone(data.phone);
    await limit(`otp:ip:${req.ip}`, 20, 3600); await limit(`otp:phone:${hashToken(number)}`, 5, 3600);
    const code = newCode();
    await issueVerification(pool, number, data.purpose, codeHash(number,data.purpose,code,otpSecret));
    console.log(JSON.stringify({event:'development_otp',phone:number,purpose:data.purpose,code}));
    return {message:'If the number is eligible, a verification code has been sent.'};
  }

  @Post('auth/verify') async verify(@Body() input: unknown, @Res({passthrough:true}) res: Response) {
    const data = parse(z.object({phone:phoneInput,purpose:purposeInput,code:z.string().regex(/^\d{6}$/),display_name:z.string().trim().min(1).max(80).optional()}), input);
    const number = phone(data.phone); await limit(`verify:${hashToken(number)}`, 12, 3600);
    if (data.purpose === 'register' && !data.display_name) throw new BadRequestException('Display name is required.');
    const client = await pool.connect(); let userId: string | undefined;
    try {
      await client.query('BEGIN');
      await lockVerification(client, number, data.purpose);
      const result = await client.query('SELECT * FROM phone_verifications WHERE phone=$1 AND purpose=$2 AND consumed_at IS NULL ORDER BY created_at DESC LIMIT 1 FOR UPDATE', [number,data.purpose]);
      const row = result.rows[0];
      if (!row || row.attempts >= 5 || new Date(row.expires_at).getTime() <= Date.now()) { await client.query('ROLLBACK'); throw new BadRequestException('Code is invalid or expired.'); }
      await client.query('UPDATE phone_verifications SET attempts=attempts+1 WHERE id=$1',[row.id]);
      if (!safeEqual(row.code_hash,codeHash(number,data.purpose,data.code,otpSecret))) { await client.query('COMMIT'); throw new BadRequestException('Code is invalid or expired.'); }
      await client.query('UPDATE phone_verifications SET consumed_at=now() WHERE id=$1',[row.id]);
      if (data.purpose === 'register') {
        await client.query('INSERT INTO users(phone,display_name) VALUES($1,$2) ON CONFLICT(phone) DO NOTHING', [number,data.display_name]);
      } else {
        const u = await client.query('SELECT id FROM users WHERE phone=$1',[number]); userId = u.rows[0]?.id;
      }
      await client.query('COMMIT');
    } catch (err) { try { await client.query('ROLLBACK'); } catch {} throw err; } finally { client.release(); }
    if (data.purpose === 'register') return {message:'Registration verification complete. Request a new code to sign in.'};
    if (!userId) throw new UnauthorizedException('Unable to sign in.');
    const token = newToken();
    await pool.query("INSERT INTO auth_sessions(user_id,token_hash,expires_at) VALUES($1,$2,now()+interval '7 days')", [userId,hashToken(token)]);
    res.cookie('session',token,{httpOnly:true,sameSite:'strict',secure:false,path:'/',maxAge:7*24*3600*1000});
    return {message:'Signed in.'};
  }
  @Get('auth/me') async me(@Req() req: Request) { return this.store.user(req.cookies?.session); }
  @Post('auth/logout') async logout(@Req() req: Request,@Res({passthrough:true}) res: Response) {
    const token = req.cookies?.session;
    if (token) { const session = await pool.query('UPDATE auth_sessions SET revoked_at=now() WHERE token_hash=$1 RETURNING user_id',[hashToken(token)]); if(session.rows[0]) this.events.server.in(`user:${session.rows[0].user_id}`).disconnectSockets(true); }
    res.clearCookie('session',{path:'/'}); return {ok:true};
  }
  @Post('contacts') async addContact(@Req() req: Request,@Body() input: unknown) {
    const user = await this.store.user(req.cookies?.session); const data = parse(z.object({phone:phoneInput}),input); const number = phone(data.phone);
    await limit(`contact:${user.id}`, 30, 3600);
    await pool.query('INSERT INTO contacts(owner_id,phone) VALUES($1,$2) ON CONFLICT DO NOTHING',[user.id,number]);
    return {message:'Contact saved. A conversation appears when both people have added each other.'};
  }
  @Get('conversations') async conversations(@Req() req: Request) {
    const user = await this.store.user(req.cookies?.session);
    const matches = await pool.query(`SELECT other.id FROM users me JOIN contacts mine ON mine.owner_id=me.id JOIN users other ON other.phone=mine.phone JOIN contacts theirs ON theirs.owner_id=other.id AND theirs.phone=me.phone WHERE me.id=$1 AND other.id<>me.id`,[user.id]);
    for (const match of matches.rows) {
      const pair = [user.id,match.id].sort().join(':');
      const c = await pool.query('INSERT INTO conversations(pair_key) VALUES($1) ON CONFLICT(pair_key) DO UPDATE SET pair_key=EXCLUDED.pair_key RETURNING id',[pair]);
      await pool.query('INSERT INTO conversation_members(conversation_id,user_id) VALUES($1,$2),($1,$3) ON CONFLICT DO NOTHING',[c.rows[0].id,user.id,match.id]);
    }
    const r = await pool.query(`SELECT c.id,u.display_name, (SELECT body FROM messages WHERE conversation_id=c.id AND deleted_at IS NULL ORDER BY sent_at DESC,id DESC LIMIT 1) AS last_message FROM conversations c JOIN conversation_members cm ON cm.conversation_id=c.id AND cm.user_id=$1 JOIN conversation_members peer ON peer.conversation_id=c.id AND peer.user_id<>$1 JOIN users u ON u.id=peer.user_id ORDER BY c.created_at DESC`,[user.id]);
    return r.rows;
  }
  @Get('conversations/:id/messages') async messages(@Req() req:Request,@Param('id') id:string,@Query('before') before?:string) {
    const user=await this.store.user(req.cookies?.session); parse(uuid,id); if(before) parse(uuid,before); await this.store.member(user.id,id);
    const r=await pool.query(`SELECT m.id,m.client_id,m.sender_id,m.body,m.sent_at,m.edited_at,m.deleted_at, r.delivered_at,r.read_at, CASE WHEN a.message_id IS NOT NULL THEN json_build_object('filename',a.filename,'mime_type',a.mime_type,'size_bytes',a.size_bytes,'available',a.content IS NOT NULL AND a.expires_at>now()) END AS attachment FROM messages m LEFT JOIN message_receipts r ON r.message_id=m.id AND r.user_id<>m.sender_id LEFT JOIN attachments a ON a.message_id=m.id WHERE m.conversation_id=$1 AND ($2::uuid IS NULL OR (m.sent_at,m.id)<(SELECT sent_at,id FROM messages WHERE id=$2 AND conversation_id=$1)) ORDER BY m.sent_at DESC,m.id DESC LIMIT 50`,[id,before||null]);
    return r.rows.reverse();
  }
  @Get('conversations/:id/messages/:messageId') async message(@Req() req:Request,@Param('id') id:string,@Param('messageId') messageId:string) {
    const user=await this.store.user(req.cookies?.session); parse(uuid,id); parse(uuid,messageId); await this.store.member(user.id,id);
    const result=await pool.query(`SELECT m.id,m.client_id,m.sender_id,m.body,m.sent_at,m.edited_at,m.deleted_at,
      CASE WHEN a.message_id IS NOT NULL THEN json_build_object('filename',a.filename,'mime_type',a.mime_type,'size_bytes',a.size_bytes,'available',a.content IS NOT NULL AND a.expires_at>now()) END AS attachment
      FROM messages m LEFT JOIN attachments a ON a.message_id=m.id
      WHERE m.id=$1 AND m.conversation_id=$2 AND m.deleted_at IS NULL`,[messageId,id]);
    if(!result.rows[0])throw new HttpException('Message unavailable.',404);
    return result.rows[0];
  }
  @Post('conversations/:id/ask') async ask(@Req() req:Request,@Param('id') id:string,@Body() input:unknown) {
    const user=await this.store.user(req.cookies?.session); parse(uuid,id); await this.store.member(user.id,id);
    const data=parse(z.object({question:z.string().trim().min(1).max(1000)}),input);
    await limit(`ask:${user.id}`,30,3600);
    if(!process.env.OPEN_ROUTER_KEY)throw new HttpException('OpenRouter is not configured. Add OPEN_ROUTER_KEY to the root .env and recreate the api and processor services.',503);
    try{
      if(/\bsummar\w*\b|\brecap\b|\bwhat happened\b.*\b(last|past|15 days|two weeks)\b/i.test(data.question)){
        const history=await pool.query(`SELECT * FROM (
          SELECT 'message:'||m.id::text AS source_id,m.id AS message_id,m.body AS content,'message'::text AS source_type,
            NULL::text AS filename,NULL::integer AS page,NULL::float8 AS start_seconds,NULL::float8 AS end_seconds,m.sent_at
          FROM messages m LEFT JOIN attachments a ON a.message_id=m.id
          WHERE m.conversation_id=$1 AND m.deleted_at IS NULL AND a.message_id IS NULL
          UNION ALL
          SELECT 'chunk:'||c.id::text,c.source_message_id,c.content,c.source_type,a.filename,c.page,c.start_seconds,c.end_seconds,m.sent_at
          FROM retrieval_chunks c JOIN messages m ON m.id=c.source_message_id JOIN attachments a ON a.message_id=m.id
          WHERE c.conversation_id=$1 AND m.deleted_at IS NULL AND a.content IS NOT NULL AND a.expires_at>now()
        ) history WHERE sent_at>=now()-interval '15 days' ORDER BY sent_at DESC,source_id DESC LIMIT 151`,[id]);
        let truncated=history.rows.length>150;
        const messages=(truncated?history.rows.slice(0,150):history.rows).reverse().map((row:{source_id:string;message_id:string;content:string;source_type:'message'|'pdf'|'audio'|'video';filename:string|null;page:number|null;start_seconds:number|null;end_seconds:number|null;sent_at:Date|string}):RetrievedCandidate=>{
          if(row.content.length>1000)truncated=true;
          return {id:row.source_id,text:row.content.slice(0,1000),source:{message_id:row.message_id,source_type:row.source_type,filename:row.filename,page:row.page,start_seconds:row.start_seconds,end_seconds:row.end_seconds,sent_at:new Date(row.sent_at).toISOString()}};
        });
        const result=await summarizeConversationHistory(data.question,messages,truncated);
        return {answer:result.answer,citation:result.source,method:'conversation-summary-15d'};
      }
      const missing=await pool.query(`SELECT m.id,m.body FROM messages m LEFT JOIN attachments a ON a.message_id=m.id
        WHERE m.conversation_id=$1 AND m.deleted_at IS NULL AND a.message_id IS NULL AND m.embedding IS NULL
        ORDER BY m.sent_at DESC LIMIT 300`,[id]);
      if(missing.rows.length){
        const vectors=await embedTexts(missing.rows.map((row:{body:string})=>row.body));
        const client=await pool.connect();
        try{await client.query('BEGIN');for(let i=0;i<missing.rows.length;i++)await client.query('UPDATE messages SET embedding=$2::vector WHERE id=$1 AND embedding IS NULL',[missing.rows[i].id,vectorLiteral(vectors[i])]);await client.query('COMMIT');}
        catch{await client.query('ROLLBACK');throw new Error('Could not save message embeddings.');}finally{client.release();}
      }
      const [questionVector]=await embedTexts([data.question]);
      const vector=vectorLiteral(questionVector);
      const lexical=await pool.query(`SELECT * FROM (
        SELECT 'message:'||m.id::text AS id,m.id AS message_id,m.body AS content,'message'::text AS source_type,NULL::text AS source_file,NULL::integer AS page,NULL::float8 AS start_seconds,NULL::float8 AS end_seconds,m.sent_at,ts_rank_cd(to_tsvector('simple',m.body),plainto_tsquery('simple',$2)) AS score
        FROM messages m LEFT JOIN attachments a ON a.message_id=m.id WHERE m.conversation_id=$1 AND m.deleted_at IS NULL AND a.message_id IS NULL AND to_tsvector('simple',m.body) @@ plainto_tsquery('simple',$2)
        UNION ALL
        SELECT 'chunk:'||c.id::text,c.source_message_id,c.content,c.source_type,a.filename,c.page,c.start_seconds,c.end_seconds,m.sent_at,ts_rank_cd(to_tsvector('simple',c.content),plainto_tsquery('simple',$2))
        FROM retrieval_chunks c JOIN messages m ON m.id=c.source_message_id JOIN attachments a ON a.message_id=m.id
        WHERE c.conversation_id=$1 AND m.deleted_at IS NULL AND a.content IS NOT NULL AND a.expires_at>now() AND to_tsvector('simple',c.content) @@ plainto_tsquery('simple',$2)
      ) matches ORDER BY score DESC LIMIT 50`,[id,data.question]);
      const dense=await pool.query(`SELECT * FROM (
        SELECT 'message:'||m.id::text AS id,m.id AS message_id,m.body AS content,'message'::text AS source_type,NULL::text AS source_file,NULL::integer AS page,NULL::float8 AS start_seconds,NULL::float8 AS end_seconds,m.sent_at,m.embedding <=> $2::vector AS distance
        FROM messages m LEFT JOIN attachments a ON a.message_id=m.id WHERE m.conversation_id=$1 AND m.deleted_at IS NULL AND a.message_id IS NULL AND m.embedding IS NOT NULL
        UNION ALL
        SELECT 'chunk:'||c.id::text,c.source_message_id,c.content,c.source_type,a.filename,c.page,c.start_seconds,c.end_seconds,m.sent_at,c.embedding <=> $2::vector
        FROM retrieval_chunks c JOIN messages m ON m.id=c.source_message_id JOIN attachments a ON a.message_id=m.id
        WHERE c.conversation_id=$1 AND m.deleted_at IS NULL AND a.content IS NOT NULL AND a.expires_at>now()
      ) matches ORDER BY distance LIMIT 50`,[id,vector]);
      const byId=new Map<string,{candidate:RetrievedCandidate;score:number}>();
      for(const rows of [lexical.rows,dense.rows]){for(let index=0;index<rows.length;index++){
        const row=rows[index] as {id:string;message_id:string;content:string;source_type:'message'|'pdf'|'audio'|'video';source_file:string|null;page:number|null;start_seconds:number|null;end_seconds:number|null;sent_at:Date|string};
        const score=1/(60+index+1);const existing=byId.get(row.id);
        const candidate:RetrievedCandidate={id:row.id,text:row.content,source:{message_id:row.message_id,source_type:row.source_type,filename:row.source_file,page:row.page,start_seconds:row.start_seconds,end_seconds:row.end_seconds,sent_at:new Date(row.sent_at).toISOString()}};
        byId.set(row.id,{candidate,score:(existing?.score||0)+score});
      }}
      const ranked=[...byId.values()].sort((a,b)=>b.score-a.score).slice(0,10).map(item=>item.candidate);
      if(!ranked.length){const pending=await pool.query("SELECT count(*)::int AS count FROM attachment_processing_jobs WHERE conversation_id=$1 AND status IN ('pending','processing')",[id]);return {answer:pending.rows[0]?.count?'Attachments are still being processed. Try your question again shortly.':'This conversation does not contain enough searchable text to answer.',citation:null,method:'hybrid-rrf'};}
      const result=await answerFromCandidates(data.question,ranked);
      return {answer:result.answer||'This conversation does not contain enough text to answer.',citation:result.source,method:'hybrid-rrf'};
    }catch(error){
      if(error instanceof HttpException)throw error;
      const message=error instanceof Error?error.message:'';
      if(message==='OPEN_ROUTER_KEY is not configured.')throw new HttpException('OpenRouter is not configured. Add OPEN_ROUTER_KEY to the root .env and recreate the api and processor services.',503);
      if(message.startsWith('Embedding service ') || message.startsWith('OpenRouter returned HTTP ') || message==='OpenRouter is unavailable. Try again shortly.')throw new HttpException(message,502);
      throw new HttpException('Could not complete the retrieval request. Try again shortly.',502);
    }
  }
  @Get('conversations/:id/shared') async shared(@Req() req:Request,@Param('id') id:string,@Query('type') type:string,@Query('before') before?:string) {
    const user=await this.store.user(req.cookies?.session); parse(uuid,id); if(before) parse(uuid,before); await this.store.member(user.id,id);
    const category=parse(z.enum(['media','files','links']),type);
    const result=await pool.query(`SELECT m.id,m.body,m.sent_at,a.filename,a.mime_type,a.size_bytes
      FROM messages m LEFT JOIN attachments a ON a.message_id=m.id
      WHERE m.conversation_id=$1 AND m.deleted_at IS NULL
      AND ($2::uuid IS NULL OR (m.sent_at,m.id)<(SELECT sent_at,id FROM messages WHERE id=$2 AND conversation_id=$1))
      AND CASE WHEN $3='links' THEN a.message_id IS NULL AND m.body ~* 'https?://[^[:space:]<>]+'
        WHEN $3='files' THEN a.mime_type='application/pdf' AND a.content IS NOT NULL AND a.expires_at>now()
        ELSE a.mime_type LIKE ANY(ARRAY['image/%','audio/%','video/%']) AND a.content IS NOT NULL AND a.expires_at>now() END
      ORDER BY m.sent_at DESC,m.id DESC LIMIT 51`,[id,before||null,category]);
    return {items:result.rows.slice(0,50),has_more:result.rows.length>50};
  }
  @Post('conversations/:id/messages') async send(@Req() req:Request,@Param('id') id:string,@Body() input:unknown) {
    const user=await this.store.user(req.cookies?.session); parse(uuid,id); await this.store.member(user.id,id);
    const data=parse(z.object({client_id:uuid,body:z.string().trim().min(1).max(5000)}),input);
    const r=await pool.query('INSERT INTO messages(conversation_id,sender_id,client_id,body) VALUES($1,$2,$3,$4) ON CONFLICT(sender_id,client_id) DO NOTHING RETURNING *',[id,user.id,data.client_id,data.body]);
    const m=r.rows[0] || (await pool.query('SELECT * FROM messages WHERE sender_id=$1 AND client_id=$2',[user.id,data.client_id])).rows[0];
    if(m.conversation_id!==id || m.body!==data.body) throw new HttpException('Client message ID already used.',409);
    await this.events.changed(id); return m;
  }
  @Post('conversations/:id/attachments') async attach(@Req() req:Request,@Param('id') id:string,@Query('client_id') clientId:string,@Query('filename') filename:string,@Query('type') type:string) {
    const user=await this.store.user(req.cookies?.session); parse(uuid,id); parse(uuid,clientId); await this.store.member(user.id,id);
    await limit(`upload:${user.id}`, 60, 3600);
    const bytes=req.body;
    if (!Buffer.isBuffer(bytes) || !bytes.length || bytes.length>MAX_ATTACHMENT_BYTES) throw new BadRequestException('Choose a file up to 20 MB.');
    const name=parse(z.string().min(1).max(255),filename).replace(/[\x00-\x1f\x7f/\\]/g,'_');
    const mime=identifyAttachment(bytes,type,name);
    if (!mime) throw new BadRequestException('Unsupported file. Choose a PDF, image, or supported audio/video file up to 20 MB.');
    const hash=attachmentHash(bytes);
    const client=await pool.connect();
    try {
      await client.query('BEGIN');
      const inserted=await client.query('INSERT INTO messages(conversation_id,sender_id,client_id,body) VALUES($1,$2,$3,$4) ON CONFLICT(sender_id,client_id) DO NOTHING RETURNING id,sent_at',[id,user.id,clientId,'Attachment: '+name]);
      if (inserted.rows[0]) {
        await client.query("INSERT INTO attachments(message_id,filename,mime_type,size_bytes,sha256,content,expires_at) VALUES($1,$2,$3,$4,$5,$6,$7::timestamptz + interval '30 days')",[inserted.rows[0].id,name,mime,bytes.length,hash,bytes,inserted.rows[0].sent_at]);
        if(mime==='application/pdf'||mime.startsWith('audio/')||mime.startsWith('video/'))await client.query('INSERT INTO attachment_processing_jobs(conversation_id,source_message_id) VALUES($1,$2) ON CONFLICT(source_message_id) DO NOTHING',[id,inserted.rows[0].id]);
      } else {
        const existing=await client.query('SELECT m.conversation_id,a.filename,a.mime_type,a.sha256 FROM messages m LEFT JOIN attachments a ON a.message_id=m.id WHERE m.sender_id=$1 AND m.client_id=$2',[user.id,clientId]);
        const row=existing.rows[0];
        if (!row || row.conversation_id!==id || row.filename!==name || row.mime_type!==mime || row.sha256!==hash) throw new HttpException('Client message ID already used.',409);
      }
      await client.query('COMMIT');
    } catch (err) { await client.query('ROLLBACK'); throw err; } finally { client.release(); }
    await this.events.changed(id); return {ok:true};
  }
  @Get('attachments/:id') async attachment(@Req() req:Request,@Param('id') id:string,@Res() res:Response) {
    const user=await this.store.user(req.cookies?.session); parse(uuid,id);
    const result=await pool.query(`SELECT a.content,a.mime_type,a.size_bytes,a.filename FROM attachments a JOIN messages m ON m.id=a.message_id JOIN conversation_members cm ON cm.conversation_id=m.conversation_id AND cm.user_id=$2 WHERE a.message_id=$1 AND a.content IS NOT NULL AND a.expires_at>now() AND m.deleted_at IS NULL`,[id,user.id]);
    if (!result.rows[0]) throw new HttpException('Attachment unavailable.',404);
    const {content,mime_type,size_bytes,filename}=result.rows[0] as {content:Buffer;mime_type:string;size_bytes:number;filename:string};
    res.setHeader('Content-Type',mime_type); res.setHeader('X-Content-Type-Options','nosniff'); res.setHeader('Cache-Control','private, no-store');
    const disposition='inline';
    res.setHeader('Content-Disposition',`${disposition}; filename*=UTF-8''${encodeURIComponent(filename).replace(/['()*]/g,c=>`%${c.charCodeAt(0).toString(16).toUpperCase()}`)}`); res.setHeader('Accept-Ranges','bytes');
    const range=req.headers.range;
    if (range) {
      const match=/^bytes=(\d+)-(\d*)$/.exec(range);
      if (!match) { res.setHeader('Content-Range',`bytes */${size_bytes}`); return res.sendStatus(416); }
      const start=Number(match[1]), end=match[2]?Math.min(Number(match[2]),size_bytes-1):size_bytes-1;
      if (start>=size_bytes || end<start) { res.setHeader('Content-Range',`bytes */${size_bytes}`); return res.sendStatus(416); }
      res.status(206).setHeader('Content-Range',`bytes ${start}-${end}/${size_bytes}`); res.setHeader('Content-Length',end-start+1); return res.send(content.subarray(start,end+1));
    }
    res.setHeader('Content-Length',size_bytes); return res.send(content);
  }
  @Post('conversations/:id/read') async read(@Req() req:Request,@Param('id') id:string) {
    const user=await this.store.user(req.cookies?.session); parse(uuid,id); await this.store.member(user.id,id);
    const changed=await pool.query(`INSERT INTO message_receipts(message_id,user_id,delivered_at,read_at) SELECT id,$2,now(),now() FROM messages WHERE conversation_id=$1 AND sender_id<>$2 ON CONFLICT(message_id,user_id) DO UPDATE SET delivered_at=COALESCE(message_receipts.delivered_at,now()),read_at=COALESCE(message_receipts.read_at,now()) WHERE message_receipts.read_at IS NULL`,[id,user.id]);
    if(changed.rowCount) await this.events.changed(id); return {ok:true};
  }
}
@Module({controllers:[Api],providers:[Store,Events]}) class AppModule {}
async function bootstrap() {
  const app=await NestFactory.create(AppModule,{bodyParser:false});
  app.use(cookieParser());
  app.enableCors({origin,credentials:true});
  app.use((req:Request,res:Response,next:()=>void)=>{ if(!['GET','HEAD','OPTIONS'].includes(req.method) && req.headers.origin!==origin) { res.status(403).json({message:'Invalid origin'}); return; } next(); });
  app.use('/api/conversations/:id/attachments',express.raw({type:'application/octet-stream',limit:MAX_ATTACHMENT_BYTES}));
  app.use(express.json({limit:'100kb'}));
  const cleanup=()=>pool.query('UPDATE attachments SET content=NULL WHERE content IS NOT NULL AND expires_at<=now()').catch(()=>console.error('Attachment cleanup failed'));
  void cleanup(); setInterval(cleanup,60*60*1000).unref();
  await app.listen(Number(process.env.PORT || 3001),'0.0.0.0');
}
bootstrap();
