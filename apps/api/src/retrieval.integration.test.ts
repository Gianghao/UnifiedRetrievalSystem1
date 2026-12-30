import { test } from 'node:test';
import { strict as assert } from 'node:assert';
import { randomUUID } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { Pool } from 'pg';
import { searchKeywords } from './retrieval';

const connectionString = process.env.TEST_DATABASE_URL;

async function withSchema(run: (pool: Pool) => Promise<void>) {
  const schema='keyword_test_'+randomUUID().replace(/-/g,'');
  const admin=new Pool({connectionString});
  // Another test file may create these at the same moment; losing that race is fine.
  for(const extension of ['pgcrypto','vector'])await admin.query(`CREATE EXTENSION IF NOT EXISTS ${extension} SCHEMA public`).catch(()=>{});
  await admin.query(`CREATE SCHEMA ${schema}`);
  const pool=new Pool({connectionString,options:`-c search_path=${schema},public`});
  try {
    for(const file of ['001_foundation','002_attachments','003_retrieval','005_keyword_search'])await pool.query(await readFile(`../../db/migrations/${file}.sql`,'utf8'));
    await run(pool);
  } finally { await pool.end(); await admin.query(`DROP SCHEMA ${schema} CASCADE`); await admin.end(); }
}

test('spelled-out numbers gain digits and nothing is removed', {skip: !connectionString}, async () => withSchema(async pool => {
  const cases: Array<[string,string[],string[]?]> = [
    // text, numbers that must be searchable, numbers that must not appear
    ['Lan nhận hai mươi thùng',['20'],['2']],
    ['hai mươi mốt, hai mươi lăm, ba mươi tư',['21','25','34']],
    ['mười người, mười hai người, mười lăm phần trăm',['10','12','15']],
    ['hai chục quả',['20']],
    ['hơn hai trăm lao động',['200']],
    ['một trăm linh năm, hai trăm năm mươi, hai trăm năm lăm',['105','250','255']],
    ['hai mươi triệu đồng',['20','20000000']],
    ['hai trăm nghìn',['200','200000']],
    ['chuyển 200.000 đồng, tổng 1.200.000',['200000','1200000']],
    ['năm một nghìn bảy trăm tám chín',['1789']],
    ['năm hai nghìn không trăm hai sáu',['2026']],
    ['năm hai nghìn không trăm hai mươi sáu',['2026']],
    ['sinh năm một chín chín ba',['1993']],
    ['vào năm hai không ba mươi sáng nay',['2030']],
    ['hai tư giờ',['24']],
    ['quý ba, tầng bảy, thứ năm, tháng tư',['3','7','5','4']],
    // "năm" is also "year": it must not become 5, nor turn 60 years into 65
    ['sáu mươi năm',['60'],['65','5']],
    ['hai trăm năm trước',['200'],['205','250','5']],
    ['năm nay đầu tư không tốt',[],['5','4','0']],
    ['hai mươi ba mươi',['20','30'],['23']],
    ['hai, ba trăm',['2','300']],
    // typed without accents
    ['hai muoi thung',['20'],['2']],
    ['hai tram nam muoi nghin',['250','250000']],
    ['muoi hai nguoi',['12']],
    ['thu nam hop nha',['5']],
    ['mua muoi, chieu nam nghi sau',[],['10','5','6']],
    ['hai muoi trieu'.toUpperCase(),['20','20000000']],
  ];
  for(const [text,present,absent=[]] of cases){
    const tokens:string[]=(await pool.query("SELECT tsvector_to_array(to_tsvector('simple',keyword_text($1))) AS t",[text])).rows[0].t;
    for(const n of present)assert.ok(tokens.includes(n),`${text} should include ${n}, got ${tokens}`);
    for(const n of absent)assert.ok(!tokens.includes(n),`${text} should not include ${n}, got ${tokens}`);
    const original:string[]=(await pool.query("SELECT tsvector_to_array(to_tsvector('simple',$1)) AS t",[text.replace(/\./g,'')])).rows[0].t;
    for(const word of original)assert.ok(tokens.includes(word),`${text} lost ${word}`);
  }
  const nfd=(await pool.query("SELECT keyword_text($1) AS a,keyword_text($2) AS b",['hai mươi'.normalize('NFD'),'hai mươi'])).rows[0];
  assert.equal(nfd.a,nfd.b);
}));

test('keyword search matches any word, numbers in both forms, and questions without accents', {skip: !connectionString}, async () => withSchema(async pool => {
  const [a,b]=(await pool.query("INSERT INTO users(phone,display_name) VALUES ('+12025550131','A'),('+12025550132','B') RETURNING id")).rows.map(row=>row.id);
  const [chat,other]=(await pool.query("INSERT INTO conversations(pair_key) VALUES ('one'),('two') RETURNING id")).rows.map(row=>row.id);
  const say=async(body:string,conversation=chat,deleted=false)=>(await pool.query('INSERT INTO messages(conversation_id,sender_id,client_id,body,deleted_at) VALUES($1,$2,gen_random_uuid(),$3,CASE WHEN $4 THEN now() END) RETURNING id',[conversation,a,body,deleted])).rows[0].id as string;
  const wifi=await say('Mật khẩu wifi là bienxanh2024');
  const words=await say('Lan nhận hai mươi thùng hàng');
  const digits=await say('Hùng nhận 20 thùng sơn');
  const three=await say('Vy nhận ba mươi thùng hàng');
  const plain=await say('da gui bao gia cho khach roi');
  for(const filler of ['mai ăn gì vậy','là sao','ok a','tối nay họp nha','khấu trừ lương'])await say(filler);
  await say('mật khẩu wifi của phòng khác',other);
  await say('mật khẩu wifi cũ',chat,true);
  const find=async(question:string)=>(await searchKeywords(pool,chat,question)).map(row=>row.message_id);

  assert.equal((await find('mật khẩu wifi là gì vậy'))[0],wifi);
  assert.equal((await find('mat khau wifi la gi vay'))[0],wifi);
  assert.equal((await find('MẬT KHẨU WIFI'.normalize('NFD')))[0],wifi);
  for(const question of ['ai nhận 20 thùng','ai nhận hai mươi thùng','ai nhan 20 thung','ai nhan hai muoi thung']){
    assert.deepEqual(new Set((await find(question)).slice(0,2)),new Set([words,digits]),question);
  }
  assert.equal((await find('30 thùng'))[0],three);
  assert.equal((await find('da gui bao gia chua'))[0],plain);
  assert.ok(!(await find('khẩu')).some(id=>id!==wifi),'an accented question must not match khấu');
  assert.deepEqual(await find('xyzzy'),[]);
  assert.deepEqual(await find('???'),[]);
  assert.equal((await find('mật khẩu wifi')).length,1,'other conversations and deleted messages stay out');

  // Attachment text is searched the same way, and disappears when the attachment expires.
  const file=await say('Attachment: a.wav');
  await pool.query("INSERT INTO attachments(message_id,filename,mime_type,size_bytes,sha256,content,expires_at) VALUES($1,'a.wav','audio/wav',1,repeat('0',64),'x',now()+interval '1 day')",[file]);
  await pool.query("INSERT INTO retrieval_chunks(conversation_id,source_message_id,locator_key,source_type,source_file,start_seconds,content,embedding) VALUES($1,$2,'0','audio','a.wav',3,'TỪNG GIÀNH HƠN BỐN MƯƠI GIẢI THƯỞNG',(SELECT array_agg(0.1)::vector FROM generate_series(1,1536)))",[chat,file]);
  const [hit]=await searchKeywords(pool,chat,'40 giải thưởng');
  assert.equal(hit.source_type,'audio'); assert.equal(hit.message_id,file); assert.equal(hit.source_file,'a.wav'); assert.equal(hit.start_seconds,3);
  assert.ok(!(await find('attachment')).length,'attachment placeholder messages are not searched');
  await pool.query("UPDATE attachments SET expires_at=now()-interval '1 second'");
  assert.ok(!(await find('40 giải thưởng')).includes(file));
}));
