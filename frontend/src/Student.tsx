import {useState,useEffect,useRef} from 'react'
import {ArrowUpRight, ArrowRight, Check, CircleCheck, PencilLine, Clock3, Save,BookOpen,Target,ListChecks,NotebookPen,MessagesSquare,Lightbulb} from 'lucide-react'
import {type Answer,type Version,type Task,type Work,type T, useApp, useAction, ErrorLine, ApiError, request, Pair, workLabels, when, Back, Primary, comments, fields, Empty, Refresh, Report} from './lib'
import {Info} from './Explore'
import {TaskArt} from './Illustrations'

function GuestAccess(){
 const {state,t}=useApp()
 if(state.user)return null
 return <p className="guestAccess"><strong>{t('Самопроверка без входа.','Кірмей-ақ өзіңді тексер.')}</strong>{' '}
  {state.demo?t('Чтобы отправить ответ и увидеть разбор, выбери роль ученика без регистрации. Это учебная пара.', 'Жауапты жіберіп, пікірді көру үшін тіркелмей оқушы рөлін таңда. Бұл оқу жұбы.'):
    t('Войди в аккаунт, только если хочешь отправить работу наставнику и вернуться за отзывом.','Жұмысыңды тәлімгерге жіберіп, пікірін кейін оқығың келсе ғана тіркелгіңе кір.')}</p>
}
export function TaskView({task:q}:{task:Task}){
 const {state,t,lang}=useApp()
 const w=state.works.find(w=>w.taskId===q.id), mentor=state.user?.role==='mentor'
 return <section className="page">
  <Back/>
  <div className="taskHead">
   <div className="stack">
    <div className="eyebrow">{q.profession} · {q.place}</div>
    <h1>{q.title}</h1>
    <Info task={q}/>
   </div>
   <TaskArt slug={q.slug}/>
  </div>
  <div className="split wide">
   <div className="brief">
    <h2><BookOpen/>{t('Ситуация','Жағдай')}</h2><p className="intro">{q.context}</p>
    <h2><Target/>{t('Что получится','Нәтиже')}</h2><p>{q.result}</p>
    <h2><ListChecks/>{t('На что обратить внимание','Неге назар аудару керек')}</h2>
    <Criteria q={q}/>
    <GuestAccess/>
   </div>
   <aside className="paper stack">
    <div><small>{t('Навык','Дағды')}</small><h3>{q.skill}</h3></div>
    <dl>{[
     [t('Организатор','Ұйымдастырушы'),q.orgName],
     [t('Проверяет','Тексереді'),q.mentorName],
     [t('Язык','Тіл'),q.language==='both'?'ҚАЗ / РУС':q.language==='ru'?'Русский':'Қазақша'],
     [t('Возраст','Жас'),q.minAge+'–'+q.maxAge],
     [t('Свободно мест','Бос орын'),q.remaining+' / '+q.capacity],
     [t('Первая отправка до','Алғашқы жіберу мерзімі'),when(q.deadline,lang)],
     [q.demo&&q.slug?t('Пара работает до','Жұптың мерзімі'):t('Ответ до','Жауап мерзімі'),when(q.replyBy,lang)]
    ].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
    {!mentor?<><a className="btn primary" href={'#workspace/'+q.id}>{w?t('Открыть работу','Жұмысты ашу'):t('Начать пробу','Сынақты бастау')}<ArrowRight/></a>
    <small>{t('Черновик не занимает место. Оно закрепится при отправке.','Нобай орын алмайды. Орын жіберу кезінде бекітіледі.')}</small></>:<a className="btn" href="#mentor">{t('Вернуться в очередь','Кезекке оралу')}</a>}
   </aside>
  </div>
  <Report id={q.id}/>
 </section>
}
function Criteria({q}:{q:Task}){return <ul className="criteria">{q.criteria.map((x,i)=><li key={i}><CircleCheck/>{x}</li>)}</ul>}
export function Student(){
 const {state,t,lang}=useApp()
 const works=state.works, [filter,choose]=useState('all')
 const skills=new Set(works.filter(w=>w.versions.length).map(w=>state.tasks.find(q=>q.id===w.taskId)?.skill).filter(Boolean))
 const cta=(w:Work)=>w.status==='draft'?t('Продолжить','Жалғастыру'):w.status==='done'||w.status==='revise'?t('Посмотреть разбор','Талдауды көру'):t('Открыть работу','Жұмысты ашу')
 const keyWork=['revise','draft','reviewing','submitted','done'].map(s=>works.find(w=>w.status===s)).find(Boolean)
 const groups=[['all',t('Все','Барлығы')],['draft',t('Черновики','Нобайлар')],['wait',t('Жду ответа','Жауап күтемін')],['revise',t('Доработать','Толықтыру')],['done',t('Завершённые','Аяқталған')]]
 const inGroup=(w:Work,group:string)=>group==='all'||group===w.status||(group==='wait'&&['submitted','reviewing'].includes(w.status))
 const items=works.filter(w=>inGroup(w,filter))
 return <section className="page stack">
  <div className="row"><h1>{t('Мои пробы','Сынақтарым')}</h1><Refresh/></div>
  {keyWork?<div className="paper accent row nextWork">
   <div><div className="eyebrow dot">{keyWork.notice||workLabels(t)[keyWork.status]}</div>
   <h2>{keyWork.taskTitle}</h2>
   {keyWork.status==='draft'&&<p>{t('Черновик сохранён. Продолжи с того же места.','Нобай сақталды. Тоқтаған жеріңнен жалғастыр.')}</p>}
   {keyWork.status==='done'&&<p>{t('Открой отзыв и выбери следующий шаг.','Пікірді оқып, келесі қадамыңды таңда.')}</p>}
   {['reviewing','submitted'].includes(keyWork.status)&&!keyWork.notice&&<p>{t('Ответ до ','Жауап мерзімі ')}{when(keyWork.replyBy,lang)}</p>}
   {keyWork.status==='revise'&&<p>{t('Есть замечание к твоему решению','Шешімің бойынша ұсыныс бар')}</p>}</div>
   <a className="btn dark" href={'#workspace/'+keyWork.taskId}>{cta(keyWork)}<ArrowRight/></a>
  </div>:<Empty title={t('Начни с первой пробы','Алғашқы сынақтан баста')}/>}
  {works.length>0&&<div className="workList"><div className="actions">{groups.map(([f,l])=><button key={f} className="btn slim" aria-pressed={filter===f} onClick={()=>choose(f)}>{l} <span>{works.filter(w=>inGroup(w,f)).length}</span></button>)}</div>
   {items.map(w=><a className="workRow" key={w.id} href={'#workspace/'+w.taskId}>
    <TaskArt slug={state.tasks.find(q=>q.id===w.taskId)?.slug||''} size={66}/>
    <div><h3>{w.taskTitle}</h3><span className="muted">{w.notice||workLabels(t)[w.status]} · {w.mentorName}</span></div>
    <div>{w.status==='draft'?<PencilLine/>:w.status==='done'?<CircleCheck/>:<Clock3/>} {w.versions.length?t('Версия ','Нұсқа ')+w.versions.length:''}
    {['submitted','reviewing'].includes(w.status)&&<small>{t('Ответ до ','Жауап мерзімі ')}{when(w.replyBy,lang)}</small>}</div><ArrowUpRight/>
   </a>)}
   {!items.length&&<p className="empty">{t('Здесь пока нет работ','Мұнда әзірге жұмыс жоқ')}</p>}</div>}
  {skills.size>0&&<section className="skills">
   <h2>{t('Навыки в отправленных работах','Жіберілген жұмыстардағы дағдылар')}</h2>
   <ul>{[...skills].map(skill=><li key={skill}><CircleCheck/>{skill}</li>)}</ul>
  </section>}
  <Pair/>
 </section>
}
function answers(t:T,v:Version){
 return [v.solution,v.reason,v.check].map((x,i)=><div key={i}><h4>{fields(t)[i]}</h4><p>{x}</p></div>)
}
export function History({w}:{w:Work}){
 const {t,lang,state}=useApp()
 const first=w.versions[0],latest=w.versions.at(-1)
 const changed=(['solution','reason','check'] as const).filter(k=>first?.[k]!==latest?.[k])
 return <div className="stack">
 {w.versions.length>1&&latest&&<details className="compare">
  <summary>{t('Сравнить версии','Нұсқаларды салыстыру')} 1 → {latest.number}</summary>
  {changed.length?changed.map(k=><div key={k} className="changeRow">
   <h4>{fields(t)[k==='solution'?0:k==='reason'?1:2]}</h4>
   {[first,latest].map(v=><div key={v.number}><small>{t('Версия','Нұсқа')} {v.number}</small><p>{v[k]}</p></div>)}
  </div>):<p>{t('Текст ответов совпадает.','Жауаптардың мәтіні бірдей.')}</p>}
 </details>}{w.versions.map((v,i)=><section key={v.number} className="history">
  <article className="stack">
   <div><div className="eyebrow dot">{t('Версия','Нұсқа')} {v.number}</div><h3>{i?t('Что я изменил','Нені өзгерттім'):t('Первая попытка','Алғашқы талпыныс')}</h3><small>{when(v.created,lang)}</small></div>
   {answers(t,v)}
  </article>
  {v.review&&<article className="stack annotation">
   <div><div className="eyebrow"><MessagesSquare/>{workLabels(t)[v.review.decision]}</div><h3>{state.demo?t('Учебный разбор','Оқу талдауы'):t('Совет специалиста','Маманның кеңесі')}</h3><small>{when(v.review.created,lang)}</small></div>
   {[v.review.strength,v.review.advice,v.review.next].map((x,j)=><div key={j}><h4>{j===1?t('Что улучшить','Нені жақсарту керек'):comments(t)[j]}</h4><p>{x}</p></div>)}
  </article>}
 </section>)}</div>
}
const local=new Map<number,Answer>()
const guestKey=(id:number)=>'jy-temporary-'+id
const blank:Answer={solution:'',reason:'',check:''}
export const returnKey='jy-temporary-return'
const warnUnsaved=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=true}
function readGuest(key:string):Answer|undefined{
 try{
  const a=JSON.parse(sessionStorage.getItem(key)||'null')
  if(a&&[a.solution,a.reason,a.check].every(v=>typeof v==='string'))return a
 }catch{sessionStorage.removeItem(key)}
}
export function clearDrafts(){
 local.clear()
 window.removeEventListener('beforeunload',warnUnsaved)
 for(const k of Object.keys(sessionStorage))if(k.startsWith('jy-temporary-'))sessionStorage.removeItem(k)
}
function Editor({q,w}:{q:Task,w?:Work}){
 const {t,lang,post,state,auth,refresh}=useApp(), {error,run,busy,setError}=useAction()
 const key=guestKey(q.id), [guest]=useState(()=>readGuest(key))
 const initial=local.get(q.id)||w?.draft||guest||w?.versions.at(-1)||blank
 const [answer,set]=useState<Answer>(()=>({solution:initial.solution||'',reason:initial.reason||'',check:initial.check||''}))
 const [chooseDraft,choose]=useState(Boolean(guest&&w?.draft&&!local.has(q.id)))
 const [closed,lock]=useState(false)
 const [checked,mark]=useState(''),[status,saveStatus]=useState(''),[saveError,fail]=useState('')
 const [edit,changed]=useState(w?.status!=='revise')
 const [dirty,setDirty]=useState(!!guest||!!local.get(q.id))
 const sendKey=useRef(''), guard=useRef(false), saving=useRef(Promise.resolve())
 const baseNumber=w?.versions.length||0
 const student=state.user?.role==='student'
 const data={taskId:q.id,...answer,baseNumber}
 const persist=()=>{
  if(!student||guard.current||chooseDraft)return saving.current
  saveStatus('saving')
  const pending=async()=>{
   if(guard.current)return
   try{
    await post('draft',data)
    sessionStorage.removeItem(key)
    if(answer===local.get(q.id)){local.delete(q.id);setDirty(false);saveStatus('saved')}
    else saveStatus('')
    fail('')
   }catch(e){fail((e as Error).message);saveStatus('')}
  }
  saving.current=saving.current.then(pending)
  return saving.current
 }
 useEffect(()=>{
  if(!student||!dirty||chooseDraft)return
  local.set(q.id,answer)
  const id=setTimeout(persist,800)
  return ()=>clearTimeout(id)
 },[answer,dirty,student,chooseDraft])
 useEffect(()=>{mark('');fail('')},[lang])
 useEffect(()=>{
  if(!student||!dirty)return
  window.addEventListener('beforeunload',warnUnsaved)
  return ()=>window.removeEventListener('beforeunload',warnUnsaved)
 },[student,dirty])
 function update(k:keyof Answer,v:string){
  const a={...answer,[k]:v}
  set(a);setDirty(true);mark('');saveStatus('');sendKey.current=''
  if(student)local.set(q.id,a)
  else if(Object.values(a).some(Boolean))sessionStorage.setItem(key,JSON.stringify(a))
  else sessionStorage.removeItem(key)
 }
 const hasText=(value:string)=>/[\p{L}\p{N}]/u.test(value)
 const completed=Object.values(answer).filter(hasText).length
 const complete=completed===3
 if(!edit)return <button className="btn primary" onClick={()=>changed(true)}>{t('Улучшить ответ','Жауапты жақсарту')}<PencilLine/></button>
 if(chooseDraft&&guest&&w?.draft)return <section className="paper stack">
  <h2>{t('Какой черновик продолжить?','Қай нобайды жалғастырасың?')}</h2>
  <p>{t('В аккаунте уже есть ответ. Сравни его с тем, который начал до входа. Сохраним выбранную версию.','Аккаунтта жауап бар. Оны жүйеге кірмей тұрып бастаған нұсқаңмен салыстыр. Таңдаған нұсқаң сақталады.')}</p>
  {[w.draft,guest].map((a,i)=><div className="stack line" key={i}>
   <h3>{i?t('До входа','Кіргенге дейін'):t('В аккаунте','Аккаунтта')}</h3>
   <p>{[a.solution,a.reason,a.check].join('\n')}</p>
   <button className="btn" onClick={()=>{
    set(a);setDirty(!!i);choose(false)
    if(!i)sessionStorage.removeItem(key)
   }}>{i?t('Использовать гостевой ответ','Қонақ ретіндегі жауапты алу'):t('Оставить ответ из аккаунта','Аккаунттағы жауапты қалдыру')}</button>
  </div>)}
 </section>
 return <div className="split writing">
  <article className="stack">
   <h2><BookOpen/>{t('Задание','Тапсырма')}</h2>
   <p>{q.context}</p><p>{q.prompt}</p><p className="notice"><Lightbulb/>{q.followup}</p>
   {q.slug==='teaching'&&q.demo?<details className="gameHelp">
    <summary>{t('Подсказка и пример ответа','Кеңес пен жауап үлгісі')}</summary>
    <p>{t('Придумай два одинаковых знака и один лишний. Что у первых двух общего?', 'Екі бірдей және бір артық белгі ойлап тап. Алғашқы екеуінің қандай ортақ белгісі бар?')}</p>
    <ol>
     <li>{t('Правила. «Найди … Затем положи рядом …»','Ереже. «… тап. Сосын жанына … қой.»')}</li>
     <li>{t('Почему так. «Даже без цвета видно …»','Себебі. «Түссіз болса да … көрінеді.»')}</li>
     <li>{t('Проверка. «На новых карточках без подсказки …»','Тексеру. «Жаңа суреттерден көмексіз …»')}</li>
    </ol>
   </details>:<><h3>{t('Как подойти к задаче','Қалай орындауға болады')}</h3><p>{q.example}</p></>}
   <h3><ListChecks/>{t('Критерии проверки','Тексеру өлшемдері')}</h3>
   <Criteria q={q}/>
  </article>
  <form className="paper stack" autoComplete="off" noValidate={!student} onSubmit={e=>{
   e.preventDefault()
   if(!student){auth();return}
   run(async()=>{
    guard.current=true;fail('');lock(false)
    try{
     await saving.current
     sendKey.current ||= crypto.getRandomValues(new Uint32Array(4)).join('-')
     await post('submit',{...data,key:sendKey.current})
     local.delete(q.id);sessionStorage.removeItem(key)
     window.scrollTo({top:0})
    }catch(e){
     if(e instanceof ApiError&&['closed','full','sent','changed','expired'].includes(e.code)){
      lock(true)
      await refresh().catch(()=>{})
     }
     throw e
    }finally{guard.current=false}
   })
  }}>
   <div className="completion">
    <div className="row"><span><NotebookPen/>{t('Заполнено полей','Толтырылған өрістер')}</span><strong>{completed} / 3</strong></div>
    <progress aria-label={t('Заполнено полей','Толтырылған өрістер')} max={3} value={completed}/>
   </div>
   <h2>{baseNumber?t('Что я изменил','Нені өзгерттім'):t('Первая попытка','Алғашқы талпыныс')}</h2>
   <small>{t('Не указывай личные данные. Если помогал ИИ, расскажи, как проверил ответ.','Жеке деректерді жазба. ЖИ көмектессе, жауабын қалай тексергеніңді түсіндір.')}</small>
   {(['solution','reason','check'] as const).map((k,i)=><label key={k}>{fields(t)[i]}<textarea required name={k} disabled={busy} maxLength={3000} rows={i?3:4} value={answer[k]} onChange={e=>update(k,e.target.value)}/></label>)}
   {Object.values(answer).some(value=>value&&!hasText(value))&&
    <small role="status">{t('В каждом поле нужны буквы или цифры.','Әр өрісте әріптер немесе сандар болуы керек.')}</small>}
   <div className="row">
    <button type="button" disabled={busy||!complete} className="btn slim selfCheck" onClick={()=>run(async()=>mark((await request<{text:string}>('check',lang,data)).text))}>{t('Самопроверка','Өзіңді тексеру')}</button>
    {student?<button type="button" className="link" disabled={busy||status==='saving'} onClick={()=>{setError('');persist()}}><Save/>{t('Сохранить черновик','Нобайды сақтау')}</button>:Object.values(answer).some(Boolean)&&<button type="button" className="back" onClick={()=>{set(blank);mark('');sessionStorage.removeItem(key);setError('')}}>{t('Стереть ответ','Жауапты өшіру')}</button>}
   </div>
   {checked&&<p className="notice checked" role="status"><CircleCheck/>{checked}</p>}
   {student?<small aria-live="polite">{status==='saving'?t('Сохраняем…','Сақталуда…'):status==='saved'?t('Черновик сохранён','Нобай сақталды'):t('Черновик не занимает место.','Нобай орын алмайды.')}</small>:<small>{t('До входа ответ хранится в этой вкладке. Войди для отправки.','Кіргенге дейін жауап осы қойындыда сақталады. Жіберу үшін кір.')}</small>}
   <ErrorLine error={error||saveError}/>
   {closed||(!baseNumber&&q.status!=='open')?<><p className="notice">{t('Можно сохранить ответ и выбрать другую открытую пробу.','Жауабыңды сақтап, басқа ашық сынақ таңдауға болады.')}</p><a href="#catalog" className="link">{t('Выбрать другую пробу','Басқа сынақ таңдау')}<ArrowRight/></a></>:
   <Primary busy={busy} disabled={student&&!complete}>{student?(baseNumber?t('Отправить новую версию','Жаңа нұсқаны жіберу'):t('Отправить решение','Шешімді жіберу')):complete?t('Войти и отправить','Кіріп, жіберу'):t('Войти и продолжить','Кіріп, жалғастыру')}</Primary>}
  </form>
 </div>
}
export function Workspace({task:q,work:w}:{task?:Task,work?:Work}){
 const {t,state,lang}=useApp()
 if(!q||state.user?.role==='mentor')return <Empty title={t('Проба недоступна','Сынақ қолжетімсіз')}/>
 const waiting=w&&['submitted','reviewing'].includes(w.status)
 return <section className="page stack">
  <div className="row"><Back to={state.user?'dashboard':'task/'+q.id}>{state.user?t('Мои пробы','Сынақтарым'):t('Условия пробы','Сынақ шарттары')}</Back>{waiting&&<Refresh/>}</div>
  <div className="row workTitle"><h1>{q.title}</h1><Info task={q}/></div>
  <GuestAccess/>
  {w&&w.status!=='draft'&&<>
   <div className="paper row accent"><div className="stack"><h3><Check/>{workLabels(t)[w.status]}</h3>
   <p>{w.notice||[w.mentorName,waiting?t('Ответ до ','Жауап мерзімі ')+when(w.replyBy,lang):t('Обратная связь получена','Пікір алынды')].join(' · ')}</p></div>
   {waiting&&state.user?.room&&<Pair/>}</div>
   <History w={w}/>
  </>}
  {w?.status==='done'&&<a className="btn primary nextTask" href="#catalog">{t('Выбрать следующую пробу','Келесі сынақты таңдау')}<ArrowRight/></a>}
  {(!w||['draft','revise'].includes(w.status))&&<Editor q={q} w={w}/>}
  <Report id={q.id}/>
 </section>
}
