import {createContext, useContext, useRef, useState, useEffect, type ReactNode} from 'react'
import {ArrowLeft, ArrowRight, X, LoaderCircle, Flag, RotateCw, Copy, Repeat2, CircleAlert,SearchX} from 'lucide-react'
export const publicDemo = import.meta.env.VITE_PUBLIC_DEMO === '1'
export const sessionKey = 'jy-public-session'
export type Lang='ru'|'kk'
export type User={id:number,name:string,email:string,room:string,sandbox:boolean,role:'student'|'mentor'|'admin'}
export type Answer={solution:string,reason:string,check:string}
export type Version=Answer & {number:number,created:string,review:null|{strength:string,advice:string,next:string,decision:'revise'|'done',created:string}}
export type Work={id:number,taskId:number,taskTitle:string,student:string,status:'draft'|'submitted'|'reviewing'|'revise'|'done',delayed:boolean,replyBy:string|null,versions:Version[],draft:Answer|null,notice:string,mentorName:string}
export type Task={search?:{labels:string[][],roots:string[]},id:number,slug:string,minAge:number,maxAge:number,title:string,skill:string,profession:string,action:string,context:string,prompt:string,criteria:string[],example:string,followup:string,result:string,device:'phone'|'pc',minutes:number,language:Lang|'both',place:string,orgId:number,orgName:string,mentorId:number|null,mentorName:string,status:'draft'|'pending'|'open'|'paused'|'closed'|'full',approved:boolean,accepted:boolean,capacity:number,remaining:number,deadline:string|null,replyBy:string|null,demo:boolean,ownerId:number|null,reason?:string,used?:number}
export type State={demo:boolean,user:User|null,tasks:Task[],works:Work[],orgs:{id:number,name:string,place:string,status:'pending'|'verified'|'clarify'|'rejected'|'suspended',reason:string,individual:boolean,insights?:{participants:number,submitted:number,completed:number,reviews:number,revised:number,oldestWaitMinutes:number|null}}[],mentors:{id:number,name:string}[]}
export type T=(ru:string,kk:string)=>string
export const i18n=(lang:Lang):T=>(ru,kk)=>lang==='kk'?kk:ru
export function when(iso:string|null,lang:Lang){
  if(!iso)return '—'
  const months=lang==='kk'?['қаң','ақп','нау','сәу','мам','мау','шіл','там','қыр','қаз','қар','жел']:
    ['янв','фев','мар','апр','мая','июн','июл','авг','сен','окт','ноя','дек']
  // Some mobile ICU builds render Kazakh month names as “M12”.
  const parts=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Almaty',day:'numeric',month:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(new Date(iso))
  const {day,month,hour,minute}=Object.fromEntries(parts.map(p=>[p.type,p.value]))
  return day+' '+months[Number(month)-1]+', '+hour+':'+minute+' (UTC+5)'
}
export const go=(path:string)=>{location.hash=path}
export const cabinet=(u:User|null)=>u?.role==='mentor'?'mentor':u?'dashboard':'login'
export const fields=(t:T)=>[t('Моё решение','Менің шешімім'),t('Почему так','Неге бұлай?'),t('Как я проверил','Қалай тексердім')]
export const comments=(t:T)=>[t('Что получилось','Сәтті тұсы'),t('Совет специалиста','Маманның кеңесі'),t('Следующий шаг','Келесі қадам')]
export const workLabels=(t:T)=>({draft:t('Черновик','Нобай'),submitted:t('Отправлено','Жіберілді'),reviewing:t('На проверке','Тексерілуде'),revise:t('Нужна доработка','Толықтыру керек'),done:t('Завершено','Аяқталды')})
export const textFrom=(form:HTMLFormElement)=>Object.fromEntries(new FormData(form)) as Record<string,string>
export const active=(task:Task)=>task.status==='open'
export class ApiError extends Error{
  code:string
  constructor(message:string,code:string){
    super(message)
    this.code=code
  }
}
export const request=async <D,>(route:string,lang:Lang,body?:object):Promise<D>=>{
  const t=i18n(lang)
  const fail=t('Нет связи с сервером. Проверь интернет и повтори.','Серверге қосылу мүмкін емес. Интернетті тексеріп, қайтала.')
  const csrf=document.cookie.split('; ').find(k=>k.startsWith('csrftoken='))?.slice(10)||''
  const sid=publicDemo?sessionStorage.getItem(sessionKey):null
  const headers:Record<string,string>=body?{'Content-Type':'application/json','X-CSRFToken':decodeURIComponent(csrf)}:{}
  if(sid)headers['X-Jasyryn-Session']=sid
  const response=await fetch('/api/'+route+'?lang='+lang,{
    method:body?'POST':'GET',headers,
    cache:'no-store',body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(18000)
  }).catch(()=>{throw new ApiError(fail,'offline')})
  const data=await response.json().catch(()=>null)
  if(!response.ok||!data)throw new ApiError(data?.error||fail,data?.code||'server')
  if(publicDemo && sessionStorage.getItem(sessionKey)===sid){
    const session=response.headers.get('X-Jasyryn-Session')
    if(session)sessionStorage.setItem(sessionKey,session)
    else if(data.user===null)sessionStorage.removeItem(sessionKey)
  }
  return data
}
export const AppContext=createContext<{
  state:State,t:T,lang:Lang,post:(route:string,body?:object)=>Promise<State>,refresh:()=>Promise<void>,
  auth:(path?:string)=>void, returnTo:string,notify:(s:string)=>void
}>(null!)
export const useApp=()=>useContext(AppContext)
export function useAction(){
  const {lang}=useApp()
  const [busy,setBusy]=useState(false),[error,setError]=useState('')
  const guard=useRef(false)
  useEffect(()=>setError(''),[lang])
  async function run(fn:()=>Promise<void>){
    if(guard.current)return
    guard.current=true; setBusy(true);setError('')
    try{await fn()}catch(e){setError((e as Error).message)}finally{guard.current=false;setBusy(false)}
  }
  return {run,busy,error,setError}
}
export function ErrorLine({error}:{error:string}){return error?<p role="alert" className="error"><CircleAlert/>{error}</p>:null}
export function Primary({children,busy=false,disabled=false}:{children:ReactNode,busy?:boolean,disabled?:boolean}){
  return <button disabled={busy||disabled} className="btn primary">{children}{busy?<LoaderCircle className="spin"/>:<ArrowRight/>}</button>
}
export function Back({to='catalog',children}:{to?:string,children?:ReactNode}){
  const {t}=useApp()
  return <a href={'#'+to} className="back"><ArrowLeft/>{children||t('Каталог проб','Сынақтар каталогы')}</a>
}
export function Empty({title,children}:{title:string,children?:ReactNode}){
  const {t}=useApp()
  return <section className="paper empty"><SearchX/><h2>{title}</h2>{children||<a href="#catalog" className="link">{t('Перейти в каталог','Каталогқа өту')} <ArrowRight/></a>}</section>
}
export function Modal({title,children,close}:{title:string,children:ReactNode,close:()=>void}){
  const d=useRef<HTMLDialogElement>(null),{t}=useApp()
  useEffect(()=>{const el=d.current!; el.showModal(); return ()=>el.close()},[])
  return <dialog ref={d} aria-label={title} onCancel={close}>
    <div className="row"><h2>{title}</h2><button type="button" className="icon" aria-label={t('Закрыть','Жабу')} onClick={close}><X/></button></div>
    {children}
  </dialog>
}
export function Report({id}:{id:number}){
  const [visible,set]=useState(false),{t,post,notify,auth,state}=useApp(),{busy,run,error}=useAction()
  if(publicDemo)return <small>{t('Только учебные ответы. Не передавай контакты. При проблеме выйди из пары и обратись к ведущему теста.','Тек оқу жауаптарын жаз. Байланыс деректерін жіберме. Мәселе болса, жұптан шығып, сынақты жүргізушіге хабарлас.')}</small>
  const title=t('Пожаловаться','Шағымдану')
  return <><button className="back" onClick={()=>state.user?set(true):auth()}><Flag/>{title}</button>
    {visible&&<Modal title={title} close={()=>set(false)}><form className="stack" onSubmit={e=>{
      e.preventDefault();const body=textFrom(e.currentTarget)
      run(async()=>{await post('report',{taskId:id,...body});set(false);notify(t('Жалоба передана администратору','Шағым әкімшіге жіберілді'))})
    }}><label>{t('Что произошло? Не указывай личные данные.','Не болды? Жеке деректерді жазба.')}<textarea name="message" required minLength={3} maxLength={1000}/></label><ErrorLine error={error}/><Primary busy={busy}>{t('Отправить жалобу','Шағым жіберу')}</Primary></form></Modal>}</>
}
export function Refresh(){
  const {refresh,t,notify}=useApp(),{run,busy,error}=useAction()
  return <div><button className="btn slim" disabled={busy} onClick={()=>run(async()=>{await refresh();notify(t('Данные обновлены','Деректер жаңартылды'))})}><RotateCw className={busy?'spin':''}/>{t('Обновить','Жаңарту')}</button><ErrorLine error={error}/></div>
}
export function Pair(){
  const {state:{user},t,notify,post}=useApp(),{run,busy,error}=useAction()
  if(!user?.room)return null
  const student=user.role==='student'
  return <div className="notice demo">
    <span>{t('Учебная пара на 24 часа. Используй вымышленные данные.','Оқу жұбы 24 сағатқа құрылады. Ойдан шығарылған деректерді қолдан.')}</span>
    {user.sandbox&&<button className="link" disabled={busy} onClick={()=>run(async()=>{
      const s=await post('demo',{role:student?'mentor':'student'});go(cabinet(s.user))
    })}><Repeat2/>{student?t('Войти как демонаставник','Демо тәлімгер ретінде кіру'):t('Войти как демоученик','Демо оқушы ретінде кіру')}</button>}
    <details><summary>{t('Код для другого окна','Басқа терезеге арналған код')}</summary>
    <p>{t('В другом браузере открой «Войти» и введи этот код в разделе демо. Он даёт доступ к работам пары. Не публикуй код.','Басқа браузерде «Кіру» бөлімін ашып, демоға осы кодты енгіз. Ол жұптың жұмыстарына кіруге мүмкіндік береді. Кодты жариялама.')}</p>
    <input aria-label={t('Код пары','Жұп коды')} readOnly value={user.room} onFocus={e=>e.target.select()}/>
    <button className="link" onClick={async()=>{
      try{await navigator.clipboard.writeText(user.room);notify(t('Скопировано','Көшірілді'))}
      catch{notify(t('Скопируй код вручную','Кодты қолмен көшір'))}
    }}><Copy/>{t('Скопировать','Көшіру')}</button></details>
    <ErrorLine error={error}/>
  </div>
}
