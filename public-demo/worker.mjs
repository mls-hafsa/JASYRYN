// The build supplies ASSETS (Vite), TASKS and HINTS (public exercises only).
// No Django credentials, accounts, admin API, or connection to the pilot database.
const MAX_AGE = 86400000
const utf8 = new TextEncoder()
const b64 = bytes => {
  let s = ''
  for (let i = 0; i < bytes.length; i += 8192) s += String.fromCharCode(...bytes.subarray(i, i+8192))
  return btoa(s)
}
const bytes = s => Uint8Array.from(atob(s), x=>x.charCodeAt(0))
const random = size => crypto.getRandomValues(new Uint8Array(size))
const token = () => b64(random(18)).replaceAll('+','-').replaceAll('/','_')
const digest = async s => b64(new Uint8Array(await crypto.subtle.digest('SHA-256',utf8.encode(s))))
const keyFor = async code => crypto.subtle.importKey('raw', bytes(await digest('seal/'+code)), 'AES-GCM', false, ['encrypt','decrypt'])
async function seal(code, state) {
  const iv=random(12)
  const payload=utf8.encode(JSON.stringify(state))
  if (payload.length>420000) throw new Issue('limit',413)
  const out=await crypto.subtle.encrypt({name:'AES-GCM',iv},await keyFor(code),payload)
  return b64(iv)+b64(new Uint8Array(out))
}
async function unseal(code, data) {
  const result=await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes(data.slice(0,16))},await keyFor(code),bytes(data.slice(16)))
  return JSON.parse(new TextDecoder().decode(result))
}
class Issue extends Error {
  constructor(code,status=400){super(code);this.status=status}
}
const messages={
  invalid:['Проверь заполнение полей.','Өрістерді тексер.'],
  contact:['Не указывай контакты и ссылки. Используй вымышленный пример.','Байланыс деректері мен сілтемелерді жазба. Ойдан шығарылған мысал қолдан.'],
  forbidden:['Для действия нужна другая роль.','Әрекет үшін басқа рөл керек.'],
  room:['Проверь код пары. Срок доступа — 24 часа.','Жұп кодын тексер. Кіру мерзімі 24 сағат.'],
  expired:['Пара закрыта или срок истёк. Вернись ко входу.','Жұп жабылған немесе мерзімі бітті. Қайта кір.'],
  changed:['Работа изменилась. Обнови кабинет и повтори.','Жұмыс өзгерді. Кабинетті жаңартып, қайтала.'],
  limit:['Достигнут лимит демо. Попробуй позже.','Демо шегіне жеттің. Кейінірек қайтала.'],
  server:['Сервис временно недоступен. Повтори позже.','Қызмет уақытша қолжетімсіз. Кейінірек қайтала.']
}
const guard=(ok,code='invalid',status=400)=>{if(!ok)throw new Issue(code,status)}
const common={
  'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
  'Permissions-Policy':'geolocation=(), camera=(), microphone=()',
  'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'",
  'Cache-Control':'private, no-store'
}
function json(data,status=200,session=''){
  return Response.json(data,{status,headers:{...common,...(session?{'X-Jasyryn-Session':session}:{})}})
}
function field(value,min=1,max=3000) {
  guard(typeof value==='string' && value.length<=max && value.trim().length>=min)
  const v=value.trim()
  const raw=v.normalize('NFKC').replace(/\p{Cf}/gu,'').replace(/[‐‑‒–—−]/gu,'-')
  guard(!/(?:^|[^\p{L}\p{N}_])(?:иин|жсн|паспорт\p{L}*|парол\p{L}*|құпиясөз\p{L}*|мекенжай\p{L}*|telegram|whatsapp|телеграм|ватсап|инстаграм|instagram)(?!\p{L})/iu.test(raw),'contact')
  guard(!/@|https?:|www\.|(?:\p{L}+\.)+(?:kz|com|org|ru|me|net)\b|(?:\p{Nd}[\s().+-]*){7,}/iu.test(raw),'contact')
  guard(!min || /[\p{L}\p{N}]/u.test(v))
  return v
}
const iso=t=>new Date(t).toISOString()
function catalog(lang,created,works,now){
  return TASKS[lang].map(item=>{
    const done=works.some(w=>w.taskId===item.id && w.versions.length)
    const stop=created+20*3600000
    return {...item,orgId:1,ownerId:null,mentorId:2,place:'Елтоқ',demo:true,approved:true,accepted:true,
      capacity:1,remaining:done?0:1,deadline:iso(stop),replyBy:iso(created+MAX_AGE),
      status:now>=stop?'closed':done?'full':'open',
      orgName:lang==='kk'?'Оқу мысалы':'Учебный пример',
      mentorName:lang==='kk'?'Демо-тәлімгер':'Демо-наставник'}
  })
}
function present(lang,now,pair,code,role) {
  const tasks=catalog(lang,pair?.created??now,pair?.works??[],now)
  const student=role==='student'
  const works=pair?pair.works.filter(w=>student||w.versions.length).map(w=>{
    const q=tasks.find(t=>t.id===w.taskId)
    return {...w,taskTitle:q.title,student:(lang==='kk'?'Оқушы №':'Ученик №')+w.id,mentorName:q.mentorName,replyBy:q.replyBy,
      delayed:false,notice:'',draft:student?w.draft:null,versions:w.versions.map(({key,...v})=>v)}
  }):[]
  return {demo:true,user:pair?{id:student?1:2,role,name:'',email:'',sandbox:true,room:code}:null,
    tasks,works,orgs:[],mentors:[]}
}
const normalize=s=>s.toLowerCase().normalize('NFKC').replace(/ё/g,'е').trim()
function match(tasks,data,lang,now) {
  const {minutes,age,device}=data
  guard(Number.isInteger(minutes)&&minutes>0&&minutes<=1440&&['phone','pc'].includes(device))
  if(age!=null)guard(Number.isInteger(age)&&age>=1&&age<=100)
  const act=normalize(field(data.action??'',0,80)),interest=normalize(field(data.interest??'',0,160))
  const kk=lang==='kk',ranked=[],longer=[]
  const words=s=>normalize(s).match(/\p{L}+/gu)||[]
  const direct=s=>WHOLE_WORDS.includes(interest)?words(s).includes(interest):normalize(s).includes(interest)
  const tokens=words(interest)
  let pcNeeded=false
  for(const q of tasks){
    if(q.status!=='open'||!q.approved||!q.accepted||q.remaining<=0||now+60000*q.minutes>=Date.parse(q.deadline))continue
    if(age!=null&&(age<q.minAge||age>q.maxAge))continue
    const {labels,roots}=q.search
    const action=!!act && labels[2].some(s=>normalize(s)===act)
    let field=interest?labels.findIndex(pair=>pair.some(direct)):-1
    if(field<0 && roots.some(root=>tokens.some(word=>
      WHOLE_WORDS.includes(root)?word===root:word.startsWith(root))))field=0
    const exact=(!interest||field>=0)&&(!act||action)
    if(q.device==='pc'&&device==='phone'){
      if(exact)pcNeeded=true
      continue
    }
    if(q.minutes>minutes){
      if(exact)longer.push(q.minutes)
      continue
    }
    const label=[q.profession,q.skill,q.action,q.title][field]
    const reason=action?(kk?'Таңдалған әрекет':'Выбрано действие')+' «'+q.action+'»':label?
      (kk?'Қызығушылығыңа сай':'По твоему интересу')+' · '+label:
      (kk?'Құрылғыңа сай':'Подходит для твоего устройства')
    ranked.push({id:q.id,why:reason+' · '+q.minutes+' мин',exact,action,field,minutes:q.minutes})
  }
  ranked.sort((a,b)=>Number(b.action)-Number(a.action)||Number(a.field<0)-Number(b.field<0)||
    Number(b.field===0)-Number(a.field===0)||a.minutes-b.minutes||a.id-b.id)
  const result={matches:ranked.map(({id,why,exact})=>({id,why,exact})),alternative:''}
  if(ranked[0]?.exact)return result
  if(age!=null && tasks.length && tasks.every(q=>age<q.minAge||age>q.maxAge)){
    result.alternative=kk?'Жасыңа сәйкес сынақ жоқ.':'Для твоего возраста пока нет проб.'
  }else if(longer.length){
    const min=Math.min(...longer)
    result.minMinutes=min
    result.alternative=kk?'Саған сай сынаққа кемінде '+min+' минут қажет.':'Для подходящей пробы нужно хотя бы '+min+' мин.'
  }else if(pcNeeded){
    result.alternative=kk?'Бұл сынаққа компьютер қажет.':'Для этой пробы нужен компьютер.'
  }else if(!ranked.length){
    result.alternative=kk?'Осы шарттарға сай сынақ жоқ. Уақытты немесе құрылғыны өзгерт.':'Нет доступных проб с этими условиями. Измени время или устройство.'
  }else result.alternative=kk?'Дәл сәйкестік жоқ. Бұл сынақтар уақытыңа және құрылғыңа сай.':'Точного совпадения нет. Эти пробы подходят по времени и устройству.'
  return result
}
function answer(data,draft=false){
  return Object.fromEntries(['solution','reason','check'].map(k=>[k,field(data[k]??'',draft?0:1)]))
}
function change(pair,role,op,data,now,lang){
  const student=op==='draft'||op==='submit'
  guard(role===(student?'student':'mentor'),'forbidden',403)
  const works=pair.works
  if(student){
    const task=catalog(lang,pair.created,works,now).find(t=>t.id===data.taskId)
    guard(task)
    let w=works.find(v=>v.taskId===task.id)
    if(!w){
      w={id:task.id,taskId:task.id,status:'draft',versions:[],draft:null}
      works.unshift(w)
    }
    const draft=op==='draft'
    const a=answer(data,draft)
    if(!draft){
      guard(typeof data.key==='string' && /^[a-zA-Z0-9_-]{8,128}$/.test(data.key))
      const previous=w.versions.find(v=>v.key===data.key)
      if(previous){
        guard(Object.keys(a).every(k=>a[k]===previous[k]),'changed',409)
        return
      }
    }
    guard(['draft','revise'].includes(w.status) && (data.baseNumber??0)===w.versions.length,'changed',409)
    if(draft){w.draft=a;return}
    // The live pair is already checked. Only first submissions need a new place.
    guard(w.versions.length>0||task.status==='open','expired',409)
    guard(w.versions.length<6,'limit',409)
    w.versions.push({...a,number:w.versions.length+1,key:data.key,review:null,created:iso(now)})
    w.draft=null;w.status='submitted'
  }else{
    const w=works.find(w=>w.id===data.workId && w.versions.length)
    guard(w,'forbidden',403)
    if(op==='start-review'){
      guard(w.status==='submitted','changed',409)
      w.status='reviewing';return
    }
    guard(op==='review'&&w.status==='reviewing'&&data.number===w.versions.length,'changed',409)
    guard(['done','revise'].includes(data.decision))
    guard(w.versions.length<6||data.decision==='done','limit',409)
    w.versions.at(-1).review={strength:field(data.strength,5,1200),advice:field(data.advice,5,1200),
      next:field(data.next,5,1200),decision:data.decision,created:iso(now)}
    w.status=data.decision
  }
}
// The code is deliberately a shared capability. Session role is stored in the
// encrypted room, never accepted from a client on a write to an existing work.
async function api(request,env,op,lang){
  const now=Date.now()
  guard(['state','match','check','demo','logout','delete-account','draft','submit','start-review','review'].includes(op),'forbidden',404)
  guard(request.method===(op==='state'?'GET':'POST'),'forbidden',405)
  const origin=request.headers.get('Origin')
  if(origin)guard(origin===new URL(request.url).origin||origin===PUBLIC_ORIGIN,'forbidden',403)
  guard(!['cross-site','same-site'].includes(request.headers.get('Sec-Fetch-Site')),'forbidden',403)
  let data={}
  if(op!=='state'){
    guard(request.headers.get('content-type')?.split(';')[0]==='application/json','invalid',415)
    guard(Number(request.headers.get('content-length')||0)<=65536,'limit',413)
    const reader=request.body?.getReader()
    guard(reader)
    let size=0,body=''
    const decoder=new TextDecoder()
    while(true){
      const {value,done}=await reader.read()
      if(done)break
      size+=value.byteLength
      guard(size<=65536,'limit',413)
      body+=decoder.decode(value,{stream:true})
    }
    try{data=JSON.parse(body+decoder.decode())}catch{throw new Issue('invalid')}
    guard(data && Object.getPrototypeOf(data)===Object.prototype)
  }
  const sid=request.headers.get('X-Jasyryn-Session')||''
  const [oldCode,secret]=/^[\w-]{24}\.[\w-]{24}$/.test(sid)?sid.split('.'):['','']
  const joining=op==='demo'
  const code=joining&&data.room?data.room:oldCode
  guard(!code||typeof code==='string'&&/^[\w-]{24}$/.test(code),'room')
  const db=env.DB
  const stmt=(query,...args)=>db.prepare(query).bind(...args)
  if(joining){
    guard(['student','mentor'].includes(data.role))
    const bucket=await digest(Math.floor(now/600000)+'|'+(request.headers.get('CF-Connecting-IP')||'shared'))
    const rate=await stmt('INSERT INTO budgets VALUES(?,?,1) ON CONFLICT(bucket) DO UPDATE SET used=used+1 RETURNING used',bucket,now+1200000).first()
    guard(rate.used<=180,'limit',429)
    await stmt('DELETE FROM pairs WHERE expires<=?',now).run()
    await stmt('DELETE FROM budgets WHERE expires<=?',now).run()
  }
  const activeCode=code||(joining?token():'')
  const id=activeCode?await digest('lookup/'+activeCode):''
  const row=code?await stmt('SELECT * FROM pairs WHERE digest=? AND expires>?',id,now).first():null
  const pair=row?await unseal(code,row.sealed):null
  const session=secret?await digest('session/'+secret):''
  const role=pair?.sessions[session]
  if(op==='state')return json(present(lang,now,role?pair:null,code,role))
  if(op==='check'){
    const q=TASKS[lang].find(t=>t.id===data.taskId)
    guard(q);answer(data)
    return json({text:HINTS[lang][q.slug]})
  }
  if(op==='match')return json(match(catalog(lang,role?pair.created:now,role?pair.works:[],now),data,lang,now))
  if(!role&&op==='logout')return json(present(lang,now))
  if(joining&&code)guard(pair&&(data.room||role),'room',403)
  if(!joining)guard(role,'expired',403)
  if(op==='delete-account'){
    await stmt('DELETE FROM pairs WHERE digest=?',id).run()
    return json(present(lang,now))
  }
  let next=pair||{sessions:{},created:now,works:[]},newSid='',nextRole=role
  if(joining){
    if(role)delete next.sessions[session]
    const nextSecret=token()
    const known=Object.keys(next.sessions)
    if(known.length>=12)delete next.sessions[known[0]]
    next.sessions[await digest('session/'+nextSecret)]=data.role
    newSid=activeCode+'.'+nextSecret
    nextRole=data.role
  }else if(op==='logout'){
    delete next.sessions[session]
  }else change(next,role,op,data,now,lang)
  const sealed=await seal(activeCode,next)
  const write=row
    ?await stmt('UPDATE pairs SET revision=revision+1, sealed=? WHERE digest=? AND revision=? AND expires>?',sealed,id,row.revision,now).run()
    :await stmt('INSERT INTO pairs VALUES(?,1,?,?)',id,now+MAX_AGE,sealed).run()
  guard(write.meta.changes===1,'changed',409)
  return json(op==='logout'?present(lang,now):present(lang,now,next,activeCode,nextRole),200,newSid)
}
export default {
  async fetch(request,env){
    const url=new URL(request.url)
    const lang=url.searchParams.get('lang')==='kk'?'kk':'ru'
    try{
      if(url.pathname.startsWith('/api/'))return await api(request,env,url.pathname.slice(5),lang)
      const path=url.pathname==='/'?'/index.html':url.pathname
      if(!Object.hasOwn(ASSETS,path)||!['GET','HEAD'].includes(request.method))return new Response(null,{status:404,headers:common})
      const [type,content]=ASSETS[path]
      const cache=path.startsWith('/assets/')?'public, max-age=31536000, immutable':path==='/index.html'?'no-cache':'public, max-age=300'
      return new Response(request.method==='HEAD'?null:bytes(content),{headers:{...common,'Content-Type':type,'Cache-Control':cache}})
    }catch(e){
      const issue=e instanceof Issue?e:new Issue('server',503)
      return json({code:issue.message,error:messages[issue.message][lang==='kk'?1:0]},issue.status)
    }
  }
}
