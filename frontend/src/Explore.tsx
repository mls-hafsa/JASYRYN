import {ArrowRight,ArrowUpRight,Clock3,Smartphone,Monitor,MapPin,Search,SlidersHorizontal,CircleCheck,Compass,GraduationCap,Building2,NotebookPen,MessagesSquare,UsersRound,LoaderCircle} from 'lucide-react'
import {useEffect,useRef,useState} from 'react'
import {useApp, publicDemo, active, type Task, when, Empty, Primary, request, useAction, ErrorLine, textFrom, Back} from './lib'
import {TaskArt} from './Illustrations'

export function Info({task:q}:{task:Task}){
 const {t}=useApp()
 return <span className="meta"><span><Clock3/>{q.minutes} {t('мин','мин')}</span><span>{q.device==='phone'?<Smartphone/>:<Monitor/>}{q.device==='phone'?t('Телефон','Телефон'):t('Компьютер','Компьютер')}</span></span>
}

function Pathways(){
 const {state,t}=useApp()
 const mentor=state.user?.role==='mentor'
 const paths=[
  {icon:GraduationCap,title:t('Ученику','Оқушыға'),href:state.user?.role==='student'?'#dashboard':'#catalog',
   text:t('Попробуй профессию и посмотри, какие навыки уже применил.','Мамандықты байқап көріп, қандай дағдыларды қолданғаныңды біл.')},
  {icon:MessagesSquare,title:t('Наставнику','Тәлімгерге'),href:mentor?'#mentor':state.user?'#how/mentor':publicDemo?'#login':'#register/mentor',
   text:publicDemo?t('Войди в учебную пару по коду ученика и дай совет.','Оқушының кодымен оқу жұбына кіріп, кеңес бер.'):
    t('Разбери ход решения и предложи ученику следующий шаг.','Шешу жолын талдап, оқушыға келесі қадамды ұсын.')},
  {icon:Building2,title:t('Организации','Ұйымға'),href:publicDemo||state.user?.sandbox?'#how/organization':mentor?'#org':state.user?'#how/organization':'#register/organization',
   text:publicDemo?t('Узнай, как устроена работа организации в полной версии.','Толық нұсқада ұйым қалай жұмыс істейтінін біл.'):
    t('Создай пробу, назначь наставника и отслеживай результаты.','Сынақ жасап, тәлімгер тағайында және нәтижелерді бақыла.')}
 ]
 return <section className="pathways">
  <h2>{t('Твоя роль в JASYRYN','Сенің рөлің')}</h2>
  <div>{paths.map(({title,icon:Icon,href,text})=><a key={title} href={href}><Icon/><h3>{title}<ArrowUpRight/></h3><p>{text}</p></a>)}</div>
 </section>
}

export function Home(){
 const {state,t}=useApp()
 const available=state.tasks.filter(active)
 const steps=[
  {icon:Compass,title:t('Выбери пробу','Сынақ таңда'),text:t('Найди профессию или подбери задачу по интересам и времени.','Мамандықты тап немесе қызығушылығың мен уақытыңа қарай тапсырма таңда.')},
  {icon:NotebookPen,title:t('Предложи решение','Шешім ұсын'),text:t('Объясни свой выбор и сверься с подсказкой. Начать можно без регистрации.','Таңдауыңды түсіндіріп, кеңеспен салыстыр. Тіркелмей бастай аласың.')},
  {icon:MessagesSquare,title:t('Улучши ответ','Жауабыңды жақсарт'),text:t('Отправь работу на разбор. Если попросят доработать, внеси правки и сравни версии.','Жұмысыңды тексеруге жібер. Толықтыру сұралса, түзетіп, нұсқаларды салыстыр.')}
 ]
 return <>
  <section className="hero">
   <img className="heroArt" src="/flight.svg" width="820" height="480" alt="" fetchPriority="high"/>
   <div className="heroContent">
    <div className="eyebrow"><MapPin/>Елтоқ<span/> {state.demo?t('Демоверсия','Демонұсқа'):t('Профессиональные пробы','Кәсіби сынақтар')}</div>
    <h1>{t('Попробуй профессию','Мамандықты')} <em>{t('на деле','іс жүзінде сына')}</em></h1>
    <p>{t('Реши задачу из профессии, получи совет наставника и улучши свой ответ. Начни без регистрации.',
      'Мамандыққа қатысты тапсырманы орында, тәлімгерден кеңес алып, жауабыңды жақсарт. Тіркелмей баста.')}</p>
    <div className="actions">
     <a href="#match/action" className="btn primary">{t('Подобрать пробу','Сынақ таңдау')} <ArrowRight/></a>
     <a href="#match/profession" className="btn">{t('Знаю профессию','Мамандықты білемін')}</a>
    </div>
    <small className="pathNote"><UsersRound/>{state.demo?
     t('В демо роль наставника играет твой напарник.','Демода тәлімгер рөлін серігің атқарады.'):
     t('После входа работу можно отправить наставнику.','Жүйеге кірген соң жұмысты тәлімгерге жібере аласың.')}</small>
   </div>
  </section>
  <section className="homeList">
   <div className="row"><h2>{t('С чего начать','Неден бастауға болады?')}</h2><a className="link" href="#catalog">{t('Все пробы','Барлық сынақ')}{available.length>0?' ('+available.length+')':''}<ArrowRight/></a></div>
   {available.length?<div className="cards">{available.slice(0,4).map(q=><Listing key={q.id} task={q} featured/>)}</div>:<NoTasks/>}
  </section>
  <section className="overview">
   <h2>{t('Как это работает','Қалай жұмыс істейді')}</h2>
   <ol>{steps.map(({title,text,icon:Icon})=><li key={title}><Icon/><h3>{title}</h3><p>{text}</p></li>)}</ol>
   <a className="link" href="#how">{t('Подробнее о пробах','Сынақтар туралы толығырақ')}<ArrowRight/></a>
  </section>
  <Pathways/>
 </>
}
function NoTasks(){
 const {t,state}=useApp()
 return <Empty title={t('Пока нет доступных проб','Әзірге қолжетімді сынақ жоқ')}><p>{t('Ждём согласия наставника из Елтоқ. Пока можно потренироваться самостоятельно.','Елтоқтағы тәлімгердің келісімін күтеміз. Әзірге өз бетіңше жаттығуға болады.')}</p>
 <a href="#how" className="link">{t('Попробовать самопроверку','Өзіңді тексеру')}<ArrowRight/></a>
 {!state.user&&!publicDemo&&<a href="#register/mentor" className="link">{t('Стать наставником','Тәлімгер болу')}<ArrowRight/></a>}</Empty>
}
function Listing({task:q,why,featured=false}:{task:Task,why?:string,featured?:boolean}){
 const {t,lang}=useApp()
 const match=why!==undefined
 const Heading=featured?'h3':'h2'
 return <a className={match?'listing':'listing card'} href={'#task/'+q.id}>
  <TaskArt slug={q.slug} size={match?72:undefined}/>
  <div className="summary">
   <span>{q.profession}{!featured&&' · '+q.place}</span>
   <Heading>{q.title}</Heading>
   {!featured&&<p>{q.result}</p>}
   {why&&<p className="reason"><CircleCheck/>{why}</p>}
  </div>
  <div className="details">
   <Info task={q}/>
   {!featured&&<small>{q.minAge}–{q.maxAge} {t('лет','жас')} · {q.language==='both'?'ҚАЗ / РУС':q.language==='ru'?'Русский':'Қазақша'}</small>}
   {!featured&&!(q.demo&&q.slug)&&<><small>{t('Свободно мест','Бос орын')} {q.remaining}</small><small>{t('Приём до','Қабылдау мерзімі')} {when(q.deadline,lang)}</small></>}
  </div>
  <ArrowUpRight/>
 </a>
}
// Categories only group exercises for browsing. Authored tasks are never inferred from user text.
const categories=[
 {id:'tech',slugs:['data','engineering','backend'],ru:'Технологии',kk:'Технология'},
 {id:'people',slugs:['bell','teaching','law'],ru:'Общество и образование',kk:'Қоғам және білім'},
 {id:'media',slugs:['translation','journalism','design'],ru:'Языки и медиа',kk:'Тіл және медиа'},
 {id:'nature',slugs:['agriculture','ecology'],ru:'Природа',kk:'Табиғат'},
 {id:'travel',slugs:['logistics'],ru:'Логистика',kk:'Логистика'}
]

const normalize=(s:string)=>s.normalize('NFKC').toLowerCase().replace(/ё/g,'е').trim()
function includesTerm(task:Task, query:string){
 const fields=task.search?.labels.flat()??[task.title,task.skill,task.profession,task.action]
 const labels=fields.map(normalize)
 return normalize(query).split(/\s+/).every(term=>{
  const whole=['ит','it','сад','тіл','тілі'].includes(term)
  if(labels.some(s=>whole?s.match(/\p{L}+/gu)?.includes(term):s.includes(term)))return true
  return task.search?.roots.some(root=>['ит','it','сад','тіл','тілі'].includes(root)?term===root:term.startsWith(root))
 })
}

export function Catalog(){
 const heading=useRef<HTMLHeadingElement>(null)
 useEffect(()=>{heading.current?.focus({preventScroll:true})},[])
 const {t,state}=useApp()
 const [search,set]=useState(''),[device,pick]=useState(''),[time,choose]=useState(''),[language,setLang]=useState('')
 const [profession,chooseProfession]=useState('')
 const tasks=state.tasks.filter(active)
 // The first translation is a stable key when the learner switches languages.
 const key=(q:Task)=>q.search?.labels[0][0]??q.profession
 const options=new Map(tasks.map(q=>[key(q),q.profession]))
 const selected=options.has(profession)?profession:''
 const [category,chooseCategory]=useState('')
 const groups=categories.filter(f=>tasks.some(q=>f.slugs.includes(q.slug)))
 const group=groups.find(f=>f.id===category)
 const items=tasks.filter(q=>(!group||group.slugs.includes(q.slug))&&(!selected||key(q)===selected)&&(device!=='phone'||q.device==='phone')&&
  (!language||q.language==='both'||language===q.language)&&(!time||q.minutes<=Number(time))&&includesTerm(q,search))
 const reset=()=>{chooseCategory('');set('');chooseProfession('');pick('');choose('');setLang('')}
 return <section className="page">
  <div className="row"><h1 ref={heading} tabIndex={-1}>{t('Каталог проб','Сынақтар каталогы')}</h1><a href="#match/action" className="btn"><SlidersHorizontal/>{t('Подобрать пробу','Сынақ таңдау')}</a></div>
  {groups.length>0&&<div className="categories" role="group" aria-label={t('Направление','Бағыт')}>
   <button aria-pressed={!group} onClick={()=>chooseCategory('')}>{t('Все направления','Барлық бағыт')}</button>
   {groups.map(f=><button key={f.id} aria-pressed={group===f} onClick={()=>chooseCategory(f.id)}>{t(f.ru,f.kk)}</button>)}
  </div>}
  {groups.length>0&&<select className="categoryPicker" aria-label={t('Направление','Бағыт')} value={group?.id||''} onChange={e=>chooseCategory(e.target.value)}>
   <option value="">{t('Все направления','Барлық бағыт')}</option>
   {groups.map(f=><option key={f.id} value={f.id}>{t(f.ru,f.kk)}</option>)}
  </select>}
  <div className="filters">
   <label className="search"><Search/><input type="search" maxLength={100} placeholder={t('Профессия, навык или название','Мамандық, дағды немесе атау')} aria-label={t('Поиск','Іздеу')} value={search} onChange={e=>{chooseProfession('');set(e.target.value)}}/></label>
   <select aria-label={t('Профессия','Мамандық')} value={selected} onChange={e=>{set('');chooseProfession(e.target.value)}}>
    <option value="">{t('Все профессии','Барлық мамандық')}</option>
    {[...options].map(([value,label])=><option key={value} value={value}>{label}</option>)}
   </select>
   <select aria-label={t('Время','Уақыт')} value={time} onChange={e=>choose(e.target.value)}><option value="">{t('Любое время','Уақыт')}</option>{[10,15,20,30].map(m=><option key={m} value={m}>{t('До '+m+' мин',m+' минутқа дейін')}</option>)}</select>
   <select aria-label={t('Устройство','Құрылғы')} value={device} onChange={e=>pick(e.target.value)}><option value="">{t('Все устройства','Құрылғы')}</option><option value="phone">{t('Только телефон','Тек телефон')}</option></select>
   {tasks.some(q=>q.language!=='both')&&<select aria-label={t('Язык задания','Тапсырма тілі')} value={language} onChange={e=>setLang(e.target.value)}><option value="">{t('Все языки','Барлық тіл')}</option><option value="ru">Русский</option><option value="kk">Қазақша</option></select>}
  </div>
  <div className="row filterCount">
   <small role="status">{t('Найдено','Табылды')} · {items.length} / {tasks.length}</small>
   {(group||search||selected||time||language||device)&&<button className="link" onClick={reset}>{t('Сбросить фильтры','Сүзгілерді тазалау')}</button>}
  </div>
  {!tasks.length?<NoTasks/>:items.length?<div className="cards">{items.map(q=><Listing key={q.id} task={q}/>)}</div>:<Empty title={t('Совпадений нет','Сәйкестік жоқ')}>
   <p>{t('Попробуй другое название или увеличь время.','Басқа атау енгіз немесе уақытты ұзарт.')}</p>
   <a className="btn" href="#match/profession">{t('Найти похожую пробу','Ұқсас сынақ іздеу')}</a>
  </Empty>}
 </section>
}
type Results={matches:{id:number,why:string,exact:boolean}[],alternative:string,minMinutes?:number}

export function Matching({byAction}:{byAction:boolean}){
 const {t,state,lang}=useApp(), [result,set]=useState<Results>(),{run,error,busy,setError}=useAction()
 const [act,on]=useState(''), actions=[['plan',t('Спланировать','Жоспарлау')],['translate',t('Перевести','Аудару')],['check',t('Проверить','Тексеру')],['explain',t('Объяснить','Түсіндіру')]]
 // A slow response belongs only to the inputs and language it was sent with.
 const revision=useRef(0)
 const form=useRef<HTMLFormElement>(null),panel=useRef<HTMLDivElement>(null)
 const [interest,typeInterest]=useState('')
 const timed=result?.minMinutes
 function extend(){
  const control=form.current?.elements.namedItem('minutes')
  if(control instanceof HTMLInputElement&&timed){
   control.value=String(timed)
   form.current?.requestSubmit()
  }
 }
 function invalidate(){revision.current++;set(undefined);setError('')}
 useEffect(()=>{revision.current++;set(undefined);setError('')},[lang,byAction])
 useEffect(()=>{
  if(result&&matchMedia('(max-width:960px)').matches)panel.current?.focus()
 },[result])
 const matches=result?.matches??[]
 const exact=matches.filter(m=>m.exact)
 const top=exact.length?exact:matches.slice(0,3)
 const other=matches.filter(m=>!top.includes(m))
 const listing=(m:Results['matches'][number])=>{
  const task=state.tasks.find(q=>m.id===q.id)
  return task&&<Listing key={task.id} task={task} why={m.why}/>
 }
 return <section className="page"><Back to="home">{t('Главная','Басты бет')}</Back>
 <h1>{t('Подбор пробы','Сынақ таңдау')}</h1>
 <p className="matchIntro">{t('Выбери действие или введи профессию. Укажи, сколько у тебя времени и какое устройство под рукой.','Іс таңда немесе мамандықты жаз. Қанша уақытың барын және қандай құрылғы қолданатыныңды көрсет.')}</p>
 <div className="split">
 <form ref={form} className="paper stack" onChange={invalidate} onSubmit={e=>{
  e.preventDefault();const b=textFrom(e.currentTarget)
  const sent=revision.current
  set(undefined)
  run(async()=>{
   try{
    const response=await request<Results>('match',lang,{
     ...b,interest:b.interest||'',minutes:Number(b.minutes),age:b.age?Number(b.age):undefined,
     action:byAction?actions.find(a=>a[0]===act)?.[1]||'':''
    })
    if(sent!==revision.current)return
    if(!Array.isArray(response.matches)||typeof response.alternative!=='string'||
       (response.minMinutes!==undefined&&(!Number.isInteger(response.minMinutes)||response.minMinutes<1||response.minMinutes>1440))||
       response.matches.some(m=>!m||typeof m.exact!=='boolean'||typeof m.why!=='string'||!state.tasks.some(q=>q.id===m.id))){
     throw new Error(t('Каталог изменился. Обнови страницу и повтори подбор.','Каталог өзгерді. Бетті жаңартып, қайта таңда.'))
    }
    set(response)
   }catch(err){if(sent===revision.current)throw err}
  })
 }}>
 <div className="tabs"><a aria-current={byAction?'page':undefined} className={byAction?'chosen':''} href="#match/action">{t('По действию','Іс бойынша')}</a><a aria-current={!byAction?'page':undefined} className={!byAction?'chosen':''} href="#match/profession">{t('По профессии','Мамандық бойынша')}</a></div>
 {byAction?<fieldset><legend>{t('Что хочется сделать?','Не істегің келеді?')}</legend><div className="actions">{actions.map(([v,label])=><button key={v} type="button" className="btn slim" aria-pressed={act===v} onClick={()=>{on(act===v?'':v);invalidate()}}>{label}</button>)}</div></fieldset>:<label>{t('Какая профессия интересна?','Қай мамандық қызықтырады?')}<input value={interest} onChange={e=>typeInterest(e.target.value)} list="jobs" name="interest" maxLength={100} placeholder={t('Например, переводчик','Мысалы, аудармашы')}/><datalist id="jobs">{state.tasks.filter(active).map(q=><option key={q.id}>{q.profession}</option>)}</datalist></label>}
 <label>{t('Устройство','Құрылғы')}<select name="device"><option value="phone">{t('Телефон','Телефон')}</option><option value="pc">{t('Компьютер','Компьютер')}</option></select></label>
 <div className="duo"><label>{t('Есть минут','Уақытың, минут')}<input name="minutes" type="number" min={1} max={1440} required defaultValue={25}/></label><label>{t('Возраст, лет','Жасың')}<input type="number" name="age" min={1} max={100} placeholder={t('Необязательно','Міндетті емес')}/></label></div>
 <small>{t('Возраст используется только для подбора и не сохраняется.','Жас тек таңдауға қажет, сақталмайды.')}</small><ErrorLine error={error}/><Primary busy={busy}>{t('Показать пробы','Сынақтарды көрсету')}</Primary>
 </form>
 <div className="results" ref={panel} tabIndex={-1} aria-live="polite">{busy?<p role="status"><LoaderCircle className="spin"/> {t('Подбираем пробы…','Сынақтарды іздеп жатырмыз…')}</p>:!result?<div className="empty"><Compass/><h2>{t('С чего начать?','Неден бастаймыз?')}</h2><p>{t('Учтём доступное время, устройство и интересы. Объясним каждый выбор.','Бос уақытыңды, құрылғыңды және қызығушылығыңды ескеріп, әр таңдауды түсіндіреміз.')}</p></div>:<>
 <h2>{result.matches.length?result.alternative?t('Другие варианты','Басқа нұсқалар'):t('Подходящие пробы','Саған сай сынақтар'):t('Пока нет совпадений','Әзірге сәйкес сынақ жоқ')}</h2>
 {result.alternative&&<p className="notice">{result.alternative}</p>}
 {timed&&<button type="button" className="btn slim" onClick={extend}>{t('У меня есть '+timed+' мин',timed+' минутым бар')}<ArrowRight/></button>}
 {top.map(listing)}
 {other.length>0&&<details key={revision.current}><summary>{t('Ещё по времени и устройству','Уақыт пен құрылғыға сай тағы')} ({other.length})</summary>{other.map(listing)}</details>}
 <button type="button" className="back changeMatch" onClick={()=>form.current?.querySelector<HTMLElement>('fieldset button,input,select')?.focus()}>{t('Изменить условия','Шарттарды өзгерту')}</button></>}
 <a className="link" href="#catalog">{t('Весь каталог','Толық каталог')}<ArrowRight/></a></div>
 </div></section>
}
export function How(){
 const {t,state}=useApp()
 const role=location.hash.split('/')[1]
 if(role==='organization'||role==='mentor')return <section className="page narrow stack">
  <Back to="home">{t('Главная','Басты бет')}</Back>
  <h1>{role==='organization'?t('Как создать пробу','Сынақты қалай жасауға болады?'):t('Как стать наставником','Қалай тәлімгер болуға болады?')}</h1>
  <p>{t('В полной версии специалист подаёт заявку от себя или организации, описывает задачу и критерии. Администратор проверяет заявку и содержание. Наставник подтверждает сроки и число мест, затем разбирает работы учеников.','Толық нұсқада маман өз атынан немесе ұйым атынан өтінім беріп, тапсырма мен бағалау өлшемдерін сипаттайды. Әкімші өтінім мен мазмұнды тексереді. Тәлімгер мерзімдер мен орын санын растап, оқушылардың жұмысын талдайды.')}</p>
  <p className="notice">{publicDemo||state.user?.sandbox?t('В учебной паре можно проверить работу напарника. Регистрация организации доступна только в полной версии с отдельной учётной записью специалиста.','Оқу жұбында серігіңнің жұмысын тексеруге болады. Ұйымды тек толық нұсқада маманның жеке тіркелгісімен тіркеуге болады.'):t('Сейчас ты в аккаунте ученика. Для работы с организацией требуется отдельный аккаунт специалиста.','Қазір оқушының тіркелгісіндесің. Ұйыммен жұмыс істеу үшін маманның жеке тіркелгісі қажет.')}</p>
  <a className="btn primary" href={state.user?'#settings':'#login'}>{state.user?t('Мой аккаунт','Аккаунтым'):t('Войти в учебную пару','Оқу жұбына кіру')}<ArrowRight/></a>
 </section>
 return <section className="page narrow stack"><h1>{t('Как это работает','Қалай жұмыс істейді')}</h1>
 {[t('Найди пробу','Сынақ тап'),t('Покажи ход решения','Шешу жолын көрсет'),t('Сравни версии','Нұсқаларды салыстыр')].map((title,i)=><article key={i} className="step">
 <em>0{i+1}</em><div><h3>{title}</h3><p>{[
 t('Выбери интересное дело в каталоге. Увидишь условия, устройство, число мест, срок сдачи и ответа.','Каталогтан қызықты істі таңда. Шарттар, құрылғы, орын саны, тапсыру және жауап мерзімі көрсетіледі.'),
 t('Начни без регистрации. Объясни свой выбор и проверку. Перед отправкой войди в аккаунт. Только отправка занимает место.','Тіркелмей баста. Таңдауыңды және қалай тексергеніңді түсіндір. Жіберерде аккаунтқа кір. Орын жібергенде ғана бекітіледі.'),
 state.demo?t('В демопаре переключись на роль наставника или пригласи второго тестировщика по коду. Совет пишете вы сами. Реального контакта нет.','Демо жұпта тәлімгер рөліне ауыс немесе кодпен екінші сынаушыны шақыр. Кеңесті өздерің жазасыңдар. Нақты байланыс жоқ.'):t('Вернись в кабинет за советом наставника. При запросе доработки отправь новую версию.','Тәлімгердің кеңесін кабинеттен оқы. Толықтыру сұралса, жаңа нұсқа жібер.')
 ][i]}</p></div></article>)}
 <p className="notice">{publicDemo?t('Используй вымышленные данные. При проблеме выйди из пары и сообщи ведущему.', 'Ойдан шығарылған деректерді қолдан. Қиындық болса, жұптан шығып, жүргізушіге айт.'):t('Работай только с учебными данными. Не отправляй контакты, личные документы и пароли. Если что-то смущает, используй «Пожаловаться» в задании.','Тек оқу деректерін пайдалан. Байланыс деректерін, жеке құжаттар мен құпиясөздерді жіберме. Күмәндансаң, тапсырмадағы «Шағымдану» түймесін бас.')}</p>
 <details className="paper"><summary>{t('Самопроверка без наставника','Тәлімгерсіз өзіңді тексеру')}</summary>
 <p>{t('Учебный пример. В объявлении «Встреча в пятницу в 15:00» пропустили день при переводе. Предложи исправление и объясни, чем важна эта деталь.','Оқу мысалы. «Кездесу жұма күні сағат 15:00-де» хабарламасын аударғанда күнін қалдырып кетті. Түзету ұсынып, бұл деректің маңызын түсіндір.')}</p>
 <details><summary>{t('Сверить решение','Шешімді салыстыру')}</summary><p>{t('Проверь день, время и само событие. Понятно ли читателю, когда прийти?','Күнін, уақытын және оқиғаны тексер. Қашан келу керегі оқырманға түсінікті ме?')}</p></details></details>
 <a href="#catalog" className="btn primary">{t('Перейти в каталог','Каталогқа өту')}<ArrowRight/></a></section>
}
