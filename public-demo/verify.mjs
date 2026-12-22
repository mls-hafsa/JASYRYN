import {DatabaseSync} from 'node:sqlite'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import worker from './dist/server/index.js'
const db = new DatabaseSync(':memory:')
db.exec(readFileSync(new URL('drizzle/0000_pairs.sql',import.meta.url),'utf8'))
const DB = { prepare(sql) {
  const stmt=db.prepare(sql)
  return {bind(...args){return {first:()=>stmt.get(...args),run:()=>({meta:stmt.run(...args)})}}}
}}
const host='https://localhost'
const send=(path,opts)=>worker.fetch(new Request(host+path,opts),{DB})
function client(){
  const me={session:'', async call(op='state',body={},status=200,lang='ru',origin=host){
    const headers={'content-type':'application/json','origin':origin,'x-jasyryn-session':me.session}
    const res=await send('/api/'+op+'?lang='+lang,op==='state'?{headers}:{headers,method:'POST',body:JSON.stringify(body)})
    const data=await res.json()
    assert.equal(res.status,status,op+' '+data.code)
    assert.match(res.headers.get('Cache-Control'),/no-store/)
    if(data.user===null)me.session=''
    else me.session=res.headers.get('X-Jasyryn-Session')||me.session
    return data
  }}
  return me
}
const alice=client(),mentor=client(),outsider=client()
assert.equal((await send('/')).status,200)
const art=await send('/flight.svg')
assert.equal(art.status,200)
assert.match(art.headers.get('Content-Type'),/^image\/svg\+xml/)
assert.equal((await send('/bell.webp')).status,404)
const pdf=await send('/JASYRYN.pdf')
assert.equal(pdf.headers.get('Content-Type'),'application/pdf')
assert.equal((await pdf.text()).slice(0,5),'%PDF-')
const interviews=await (await send('/interviews')).text()
assert.equal(interviews.split('<article>').length-1,5)
assert.ok(interviews.includes('href="/JASYRYN.pdf"'))
for(const path of ['/JASYRYN.pdf','/interviews']) {
  assert.equal((await send(path,{method:'HEAD'})).status,200)
  assert.equal((await send(path,{method:'POST'})).status,404)
}
for(const path of ['/03_User_Research.pdf','/04_Interviews.pdf','/05_User_Testing.pdf','/06_Technical_Report.pdf','/09_Demo_Video.mp4','/SUBMISSION.zip','/docs/AI.md','/JASYRYN.pptx','/docs/custdev/README.md','/admin/','/.env','/.internal/TEAM_TASKS.md','/api/register','/api/login','/api/org','/api/reset','/api/report','/api/task','/api/admin']) {
  assert.equal((await send(path)).status,404,path)
}
const initial=await alice.call()
assert.equal(initial.tasks.length,12)
for(const q of initial.tasks){
  assert.equal('hint' in q,false)
  const input={interest:q.profession,device:'phone',minutes:q.minutes}
  const hit=await alice.call('match',input,200,'kk')
  assert.equal(hit.matches[0].id,q.id)
  assert.equal(hit.matches[0].exact,true)
  const short=await alice.call('match',{...input,minutes:q.minutes-1})
  assert.equal(short.minMinutes,q.minutes)
  assert.ok(!short.matches.some(m=>m.id===q.id))
}
for(const [lang,interest,id,answer] of [['ru','деректер',5,'50%'],['kk','дизайнер',6,'16:00']]){
  const opts={device:'phone',minutes:15,interest}
  const match=await alice.call('match',opts,200,lang)
  assert.equal(match.matches[0].id,id)
  assert.equal(match.alternative,'')
  const hint=await alice.call('check',{taskId:id,solution:'тест',reason:'пример',check:'тест'},200,lang)
  assert.ok(hint.text.includes(answer))
  const fallback=await alice.call('match',{...opts,interest:'астроном'},200,lang)
  assert.match(fallback.alternative,/Точного совпадения нет|Дәл сәйкестік жоқ/)
}
assert.equal(initial.user,null)
const a={taskId:1,solution:'Тест передачи',reason:'Проверка механики',check:'Демонстрационный ответ',baseNumber:0,key:'testSubmission1'}
await alice.call('demo',{role:'admin'},400)
await alice.call('demo',{role:'student'},403,'ru','https://foreign.invalid')
await alice.call('submit',a,403)
assert.match((await alice.call('check',a)).text,/5:00/)
const pick=await alice.call('match',{device:'phone',minutes:10,action:'Аудару'},200,'kk')
assert.equal(pick.matches[0].id,2)
for(const interest of ['итальянский повар','садовник','перевозчик','item manager']){
  const result=await alice.call('match',{minutes:15,device:'phone',interest})
  assert.match(result.alternative,/Точного совпадения нет/)
}
const it=await alice.call('match',{minutes:15,device:'phone',interest:'ИТ'})
assert.deepEqual(it.matches.filter(m=>m.why.includes('По твоему интересу')).map(m=>m.id),[1])
const room=(await alice.call('demo',{role:'student'})).user.room
assert.equal(room.length,24)
await mentor.call('demo',{role:'mentor',room})
await outsider.call('demo',{role:'mentor'})
await mentor.call('submit',a,403)
await alice.call('draft',{...a,solution:'test@example.invalid'},400)
for(const solution of ['+7 000–000–00–00','０００‐０００‐００００','Telegram: demo','ЖСН: мысал','ИИН: пример']){
  await alice.call('draft',{...a,solution},400)
}
await alice.call('submit',{...a,solution:'...'},400)
assert.equal((await alice.call('match',{minutes:15,age:13,device:'phone'},200,'kk')).alternative,'Жасыңа сәйкес сынақ жоқ.')
await alice.call('draft',a)
assert.equal((await mentor.call()).works.length,0)
assert.equal((await alice.call()).works[0].draft.reason,a.reason)
await alice.call('submit',a)
assert.equal((await alice.call('submit',a)).works[0].versions.length,1)
await alice.call('submit',{...a,solution:'Другое решение'},409)
assert.equal((await outsider.call()).works.length,0)
assert.equal((await mentor.call()).works[0].draft,null)
await outsider.call('start-review',{workId:1},403)
await alice.call('start-review',{workId:1},403)
// After first delivery closes, a requested correction still has its place.
const clock=Date.now
Date.now=()=>clock()+21*3600000
await alice.call('submit',{...a,taskId:2},409)
for (const number of [1,2]){
  await mentor.call('start-review',{workId:1})
  const review={workId:1,number,decision:number===1?'revise':'done',strength:'Тест поля 1',advice:'Тест поля 2',next:'Тест поля 3'}
  await mentor.call('review',review)
  await mentor.call('review',review,409)
  if(number===1)await alice.call('submit',{...a,baseNumber:1,solution:'Вторая версия',key:'testSubmission2'})
}
Date.now=clock
const old=alice.session
await alice.call('logout')
alice.session=old
assert.equal((await alice.call()).user,null)
const done=await alice.call('demo',{role:'student',room},200,'kk')
assert.equal(done.works[0].versions.length,2)
assert.equal(done.works[0].status,'done')
assert.match(done.works[0].taskTitle,/Қоңырауға/)
for(const row of db.prepare('SELECT * FROM pairs').all()){
  assert(!JSON.stringify(row).includes(room))
  assert(!JSON.stringify(row).includes(a.solution))
}
const subject=await alice.call('demo',{role:'mentor'})
assert.equal(subject.user.room,room)
await alice.call('delete-account')
assert.equal((await mentor.call()).user,null)
await alice.call('demo',{role:'student',room},403)
db.exec('UPDATE pairs SET expires=0')
assert.equal((await outsider.call()).user,null)
await alice.call('demo',{role:'student'})
assert.equal(db.prepare('SELECT count(*) AS n FROM pairs').get().n,1)
const result=await Promise.all([1,2].map(i=>send('/api/submit',{method:'POST',headers:{
  'content-type':'application/json','x-jasyryn-session':alice.session
},body:JSON.stringify({...a,key:a.key+i})})))
assert.deepEqual(result.map(r=>r.status).sort(),[200,409])
console.log('OK: static allowlist, access, request origin, RU/KK, filtering, self-check, encrypted pairs, isolation, duplicate/retry, versioning, logout, re-entry, deletion, expiry, concurrent writes')
