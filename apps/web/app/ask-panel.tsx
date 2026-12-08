'use client';
import { FormEvent, useState } from 'react';

const API=process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001';
type Citation={id:string;text:string;source:{message_id:string;source_type:'message'|'pdf'|'audio'|'video';filename:string|null;page:number|null;start_seconds:number|null;end_seconds:number|null;sent_at:string}};
type AskResult={answer:string;citation:Citation|null};

async function askConversation(conversation:string,question:string):Promise<AskResult>{
  const response=await fetch(`${API}/api/conversations/${conversation}/ask`,{method:'POST',credentials:'include',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})});
  if(!response.ok){const data=await response.json().catch(()=>({}));throw new Error(typeof data.message==='string'?data.message:'Could not answer that question. Try again.');}
  return response.json();
}

function sourceLabel(citation:Citation){
  const source=citation.source;
  if(source.source_type==='message')return `Message · ${new Date(source.sent_at).toLocaleString([], {dateStyle:'medium',timeStyle:'short'})}`;
  if(source.source_type==='pdf')return `${source.filename||'PDF'} · page ${source.page}`;
  const start=source.start_seconds??0;
  return `${source.filename||source.source_type} · ${Math.floor(start/60)}:${Math.floor(start%60).toString().padStart(2,'0')}`;
}

function sourceHref(citation:Citation){
  const source=citation.source;
  const url=new URL(`/api/attachments/${source.message_id}`,API);
  if(source.source_type==='pdf'&&source.page)url.hash=`page=${source.page}`;
  if((source.source_type==='audio'||source.source_type==='video')&&source.start_seconds!==null)url.hash=`t=${source.start_seconds}${source.end_seconds!==null?`,${source.end_seconds}`:''}`;
  return url.toString();
}

export default function AskPanel({conversation,name,onClose,onJump}:{conversation:string;name:string;onClose:()=>void;onJump:(messageId:string)=>void}){
  const [question,setQuestion]=useState('');
  const [result,setResult]=useState<AskResult|null>(null);
  const [asking,setAsking]=useState(false),[error,setError]=useState('');

  async function submit(event:FormEvent){event.preventDefault();if(!question.trim()||asking)return;setAsking(true);setError('');setResult(null);
    try{setResult(await askConversation(conversation,question.trim()));}
    catch(e){setError(e instanceof Error?e.message:'Could not answer that question.');}
    finally{setAsking(false);}
  }

  return <aside className="ask-panel" aria-label={`Ask about ${name}`}>
    <div className="ask-header"><div><p>Conversation assistant</p><h2>Ask {name}</h2></div><button type="button" className="ask-close" onClick={onClose} aria-label="Close assistant">×</button></div>
    <div className="ask-body">
      <form className="ask-form" onSubmit={submit}>
        <label htmlFor="conversation-question">Question</label>
        <textarea id="conversation-question" rows={3} maxLength={1000} value={question} onChange={event=>setQuestion(event.target.value)} placeholder="Ask about a message, file, or recording, or summarize the last 15 days"/>
        <button type="submit" className="primary" disabled={asking||!question.trim()}>{asking?'Searching conversation…':'Ask'}</button>
      </form>
      <div className="ask-answer" aria-live="polite" aria-busy={asking}>
        {asking&&<p className="ask-status" role="status">Searching messages and recently shared files…</p>}
        {error&&<p className="ask-error" role="alert">{error}</p>}
        {result&&<>
          <p className="ask-answer-label">Answer</p><p className="ask-answer-text">{result.answer}</p>
          {result.citation&&<div className="ask-citation"><span>Source</span>{result.citation.source.source_type==='message'?<button type="button" onClick={()=>onJump(result.citation!.source.message_id)}>{sourceLabel(result.citation)}</button>:<a href={sourceHref(result.citation)} target="_blank" rel="noopener noreferrer">{sourceLabel(result.citation)}</a>}</div>}
        </>}
        {!asking&&!result&&!error&&<p className="ask-empty">Ask a question to find the most relevant text and its source.</p>}
      </div>
      <p className="ask-privacy">Uploaded PDFs and recordings are indexed in the background. Only the question and retrieved text are sent to OpenRouter.</p>
    </div>
  </aside>;
}
