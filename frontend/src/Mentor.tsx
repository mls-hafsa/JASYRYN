import {TaskArt} from './Illustrations'
import {useState, useEffect} from 'react'
import {ArrowRight, Plus, ChevronRight, PencilLine, CircleCheck, Clock3,ListChecks,MessagesSquare,ChartColumn,Inbox} from 'lucide-react'
import {useApp, useAction, textFrom, workLabels, comments, ErrorLine, Primary, Back, Empty, Pair, Refresh, Report, go, request, when, type Work, type Task, type State, type Lang} from './lib'
import {History} from './Student'
import './mentor.css'

const needsReview=(work:Work)=>work.status==='submitted'||work.status==='reviewing'

function Review({w}:{w:Work}){
 const {post,lang,t,state,notify}=useApp(), {busy,run,error}=useAction()
 const q=state.tasks.find(q=>q.id===w.taskId)
 return <div className="stack reviewBody">
  <div className="reviewHead">
   <div className="eyebrow dot">{w.student} · {t('Версия','Нұсқа')} {w.versions.length}</div>
   <h2>{w.taskTitle}</h2>
   {needsReview(w)?<p className={w.delayed?'overdue':''}>
    {w.delayed?t('Срок ответа прошёл','Жауап беру мерзімі өтті'):t('Ответ до','Жауап мерзімі')} {when(w.replyBy,lang)}
   </p>:<p>{w.status==='revise'?t('Ждём новую версию ученика','Оқушының жаңа нұсқасын күтеміз'):t('Работа принята','Жұмыс қабылданды')}</p>}
  </div>
  {q&&<section className="reviewCriteria" data-testid="review-criteria">
   <h3><ListChecks/>{t('Критерии проверки','Тексеру өлшемдері')}</h3>
   <ol>{q.criteria.map((criterion,i)=><li key={i}>{criterion}</li>)}</ol>
   <details><summary>{t('Условие задания','Тапсырма шарты')}</summary>
    <p>{q.context}</p><p>{q.prompt}</p><p>{q.followup}</p>
   </details>
  </section>}
  <History w={w}/>
  {w.status==='submitted'&&<button className="btn primary" disabled={busy} onClick={()=>run(async()=>{await post('start-review',{workId:w.id})})}>{t('Начать проверку','Тексеруді бастау')}<ArrowRight/></button>}
  {w.status==='reviewing'&&<form className="stack paper" onSubmit={e=>{
   e.preventDefault()
   const body=textFrom(e.currentTarget),decision=(e.nativeEvent as SubmitEvent).submitter?.getAttribute('value')
   if(decision!=='done'&&decision!=='revise')return
   run(async()=>{await post('review',{workId:w.id,number:w.versions.at(-1)?.number,...body,decision});notify(t('Отзыв отправлен','Пікір жіберілді'))})
  }}>
   <h3><MessagesSquare/>{t('Разбор решения','Шешімді талдау')}</h3>
   {['strength','advice','next'].map((k,i)=><label key={k}>{comments(t)[i]}<textarea name={k} rows={2} minLength={5} maxLength={1200} required/></label>)}
   <small>{t('«Отправить отзыв» завершит пробу. Чтобы получить новую версию, запросите доработку.','«Пікір жіберу» сынақты аяқтайды. Жаңа нұсқаны алу үшін толықтыруды сұраңыз.')}</small>
   <div className="actions"><button disabled={busy} value="revise" className="btn">{t('Запросить доработку','Толықтыруды сұрау')}</button>
   <button value="done" className="btn primary" disabled={busy}>{t('Отправить отзыв','Пікір жіберу')}</button></div>
  </form>}
  <ErrorLine error={error}/><Report id={w.taskId}/>
 </div>
}
export function Mentor(){
 const {t,lang,state:{works,user}}=useApp(), [id,choose]=useState(0)
 const due=(item:Work)=>item.replyBy?Date.parse(item.replyBy):Infinity
 const pending=works.filter(needsReview).sort((a,b)=>due(a)-due(b)||a.id-b.id)
 const history=works.filter(item=>!needsReview(item))
 const w=works.find(item=>item.id===id)||pending[0]||history[0]
 function entry(item:Work){
  return <button className="queueItem" aria-pressed={item===w} key={item.id} onClick={()=>choose(item.id)}>
   <span>
    <small>{workLabels(t)[item.status]} · {item.student}</small>
    <strong>{item.taskTitle}</strong>
    {needsReview(item)&&<small className={item.delayed?'overdue':''}>
     {item.delayed?t('Просрочено','Мерзімі өтті'):t('Ответ до','Жауап мерзімі')} {when(item.replyBy,lang)}
    </small>}
   </span><ChevronRight/>
  </button>
 }
 return <section className="page stack"><div className="row"><h1>{t('Очередь наставника','Тәлімгер кезегі')}</h1><Refresh/></div>
 <Pair/>
 {w?<div className="split queue">
  <div className="reviewQueue">
   <h3><Inbox/>{t('К проверке','Тексеру керек')} · {pending.length}</h3>
   {pending.map(entry)}
   {!!history.length&&<details open={!needsReview(w)}>
    <summary>{t('Отзывы отправлены','Пікір берілді')} · {history.length}</summary>
    {history.map(entry)}
   </details>}
  </div>
  <Review key={w.id+'-'+w.versions.length} w={w}/>
 </div>:<Empty title={t('Очередь пока пуста','Кезек әзірге бос')}><p>{t('Здесь появятся работы, назначенные тебе на проверку.','Мұнда саған тексеруге берілген жұмыстар шығады.')}</p>
 {!user?.sandbox&&<a href="#org" className="link">{t('Управлять пробами','Сынақтарды басқару')}<ArrowRight/></a>}</Empty>}
 </section>
}

type Org = State['orgs'][number]
function OrganizationInsights({org}:{org:Org}){
 const {state,t}=useApp()
 const data=org.insights
 if(!data||!data.submitted)return null
 const wait=data.oldestWaitMinutes
 const duration=wait===null?t('Нет очереди','Кезек жоқ'):wait===0?'< 1 мин':
  wait<60?wait+' мин':Math.floor(wait/60)+t(' ч ',' сағ ')+(wait%60)+' мин'
 const items=[
  [t('Участники','Қатысушылар'),data.participants],
  [t('Работы отправлены','Жіберілген жұмыстар'),data.submitted],
  [t('Пробы завершены','Аяқталған сынақтар'),data.completed],
  [t('Отзывы','Пікірлер'),data.reviews],
  [t('Работы с доработкой','Толықтырылған жұмыстар'),data.revised],
  [t('Дольше всего ждут','Ең ұзақ күту уақыты'),duration]
 ]
 return <section className="orgInsights" data-testid="org-insights">
  <h3><ChartColumn/>{org.name} · {state.demo?t('Учебные данные','Оқу деректері'):t('Работы участников','Қатысушылардың жұмыстары')}</h3>
  <dl>{items.map(([label,value])=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
  <div className="completion">
   <div className="row"><span>{t('Завершено работ','Аяқталған жұмыстар')}</span><strong>{data.completed} / {data.submitted}</strong></div>
   <progress aria-label={t('Завершено работ','Аяқталған жұмыстар')} value={data.completed} max={data.submitted}/>
  </div>
  <small>{t('Учитываем сохранённые работы без черновиков. Отзывы считаем по версиям, ожидание — с последней отправки.','Сақталған жұмыстар есептеледі, нобайлар есепке кірмейді. Пікірлер әр нұсқа бойынша, күту уақыты соңғы жіберілген сәттен бастап есептеледі.')}</small>
 </section>
}

function Application({org}:{org?:Org}){
 const {post,t,notify}=useApp(),{run,busy,error}=useAction()
 const [individual,set]=useState(org?.individual??(location.hash!=='#org/apply'))
 return <form className="stack" onSubmit={e=>{
   e.preventDefault()
   const form=e.currentTarget,body=textFrom(form)
   run(async()=>{
    await post('org',{...body,individual})
    form.reset()
    form.closest('details')?.removeAttribute('open')
    notify(t('Заявка передана на проверку','Өтінім тексеруге жіберілді'))
   })
 }}>
  {!org&&<div className="tabs">
   <button type="button" aria-pressed={individual} onClick={()=>set(true)}>{t('Специалист','Маман')}</button>
   <button type="button" aria-pressed={!individual} onClick={()=>set(false)}>{t('Организация','Ұйым')}</button>
  </div>}
  <label>{individual?t('Имя и специальность','Аты-жөніңіз бен мамандығыңыз'):t('Название организации','Ұйымның атауы')}
   <input name="name" required minLength={2} maxLength={120} readOnly={!!org} defaultValue={org?.name}/>
  </label>
  <label>{t('Населённый пункт','Елді мекен')}<input name="place" defaultValue="Елтоқ" readOnly/></label>
  <label>{t('Как подтвердить связь с Елтоқ?','Елтоқпен байланысты қалай растауға болады?')}
   <small>{t('Укажите роль и учреждение, которое может её подтвердить. Без контактов и документов.','Қызметіңізді және оны растай алатын мекемені көрсетіңіз. Байланыс деректері мен құжаттарды қоспаңыз.')}</small>
   <textarea name="basis" rows={3} minLength={3} maxLength={500} required/>
  </label>
  <ErrorLine error={error}/>
  <Primary busy={busy}>{org?t('Отправить уточнение','Қосымша дерек жіберу'):t('Подать заявку','Өтінім беру')}</Primary>
 </form>
}

function OrganizationStatus({org}:{org:Org}){
 const {t}=useApp()
 const labels={
  pending:t('На проверке','Тексерілуде'),verified:t('Подтверждено','Расталды'),
  clarify:t('Нужно уточнение','Нақтылау қажет'),rejected:t('Отклонено','Қабылданбады'),
  suspended:t('Приостановлено','Тоқтатылды')
 }
 return <article className="orgStatus">
  <small>{org.individual?t('Специалист','Маман'):t('Организация','Ұйым')} · {org.place}</small>
  <h3>{org.name}</h3>
  <div className={'eyebrow dot '+(org.status==='verified'?'verified':'')}>{labels[org.status]}</div>
  {org.reason&&<p>{org.reason}</p>}
  {org.insights?.submitted===0&&<small>{t('Статистика появится после первой отправки ученика.','Оқушы алғашқы жұмысын жібергенде статистика шығады.')}</small>}
  {org.status==='clarify'&&<Application org={org}/>}
 </article>
}

function Consent({q}:{q:Task}){
 const {t,state,post,notify,lang}=useApp(), {run,busy,error}=useAction()
 const org=state.orgs.find(o=>o.id===q.orgId)
 const owner=!!org, mine=q.mentorId===state.user?.id
 const verified=org?org.status==='verified':state.orgs.some(o=>o.status==='verified')
 const others=state.mentors.filter(m=>m.id!==q.mentorId)
 const labels={
  open:t('Приём открыт','Қабылдау ашық'),full:t('Нет мест','Орын жоқ'),closed:t('Приём завершён','Қабылдау аяқталды'),
  draft:t('На модерации','Тексерілуде'),pending:t('Ждёт подтверждения','Растау күтілуде'),paused:t('Приём на паузе','Қабылдау тоқтатылды')
 }
 function change(endpoint:string,data:object,message:string){
  run(async()=>{await post(endpoint,{taskId:q.id,...data});notify(message)})
 }
 return <article className="paper stack consent">
  <div className="row">
   <div className={'eyebrow dot '+(q.status==='open'?'verified':'')}>{labels[q.status]}</div>
   {owner&&!q.used&&<a className="back" href={'#build/'+q.id}><PencilLine/>{t('Изменить','Өзгерту')}</a>}
  </div>
  <div><small>{q.orgName} · {q.language==='ru'?'Русский':'Қазақша'} · {q.minutes} мин</small><h3>{q.title}</h3></div>
  <div className="checks">
   {org&&<span>{verified?<CircleCheck/>:<Clock3/>}{verified?t('Заявка подтверждена','Өтінім расталды'):t('Нужно подтверждение заявки','Өтінімді растау қажет')}</span>}
   <span>{q.approved?<CircleCheck/>:<Clock3/>}{q.approved?t('Содержание одобрено','Мазмұн мақұлданды'):t('Нужно одобрение содержания','Мазмұнды мақұлдау қажет')}</span>
   <span>{q.accepted?<CircleCheck/>:<Clock3/>}{q.mentorName} · {q.accepted?t('Согласие получено','Келісім алынды'):t('Ждём согласия','Келісім күтілуде')}</span>
  </div>
  {q.reason&&<p className="notice">{q.reason}</p>}
  <details>
   <summary>{t('Условия и критерии','Шарттар мен өлшемдер')}</summary>
   <p>{q.context}</p><p>{q.prompt}</p><p>{q.followup}</p><p>{q.example}</p>
   <h4>{t('Результат','Нәтиже')}</h4><p>{q.result}</p>
   {q.criteria.map((s,i)=><p key={i}>{i+1}. {s}</p>)}
  </details>
  {q.accepted?<dl>
   <div><dt>{t('Занято мест','Алынған орындар')}</dt><dd>{q.used} / {q.capacity}</dd></div>
   {q.status==='open'&&<div><dt>{t('Свободно мест','Бос орын')}</dt><dd>{q.remaining}</dd></div>}
   <div><dt>{t('Приём до','Қабылдау мерзімі')}</dt><dd>{when(q.deadline,lang)}</dd></div>
   <div><dt>{t('Ответ до','Жауап мерзімі')}</dt><dd>{when(q.replyBy,lang)}</dd></div>
  </dl>:!!q.used&&<p>{t('Уже получено работ','Келіп түскен жұмыс саны')} · {q.used}</p>}
  {mine&&!q.accepted&&(verified?
   <form className="stack notice" onSubmit={e=>{
    e.preventDefault()
    const d=textFrom(e.currentTarget)
    change('accept',{capacity:Number(d.capacity),deadline:d.deadline+':00+05:00',replyBy:d.replyBy+':00+05:00'},t('Согласие на проверку сохранено','Тексеруге келісім сақталды'))
   }}>
    <h3>{t('Согласие на проверку','Тексеруге келісім')}</h3>
    <p>{t('Укажите, сколько работ вы готовы проверить. Приём должен закончиться раньше срока ответа. Время Казахстана (UTC+5).','Қанша жұмысты тексере алатыныңызды көрсетіңіз. Қабылдау жауап мерзімінен бұрын аяқталуы керек. Қазақстан уақыты (UTC+5).')}</p>
    <label>{t('Лимит работ','Жұмыс санының шегі')}
     {!!q.used&&<small>{t('Включите уже полученные работы. Минимум','Келіп түскен жұмыстарды да қосыңыз. Кемінде')} {q.used}.</small>}
     <input required name="capacity" type="number" min={q.used||1} max={100}/></label>
    <div className="duo">
     <label>{t('Приём до','Қабылдау мерзімі')}<input required name="deadline" type="datetime-local"/></label>
     <label>{t('Ответ до','Жауап мерзімі')}<input required name="replyBy" type="datetime-local"/></label>
    </div>
    <Primary busy={busy}>{t('Принять задание','Тапсырманы қабылдау')}</Primary>
   </form>:<p className="notice">{t('После подтверждения заявки здесь можно будет указать нагрузку, сроки и принять задание.','Өтінім расталғаннан кейін жүктеме мен мерзімдерді көрсетіп, тапсырманы қабылдауға болады.')}</p>)}
  {mine&&q.accepted&&<details>
   <summary>{t('Отозвать согласие','Келісімді қайтарып алу')}</summary>
   <p>{t('Приём остановится. Присланные работы сохранятся, ученики увидят сообщение о задержке.','Қабылдау тоқтайды. Келген жұмыстар сақталады, оқушылар кідіріс туралы хабарлама көреді.')}</p>
   <button className="btn slim" disabled={busy} onClick={()=>change('withdraw',{},t('Согласие отозвано','Келісім қайтарылды'))}>{t('Подтвердить отзыв согласия','Келісімді қайтарып алуды растау')}</button>
  </details>}
  {owner&&verified&&<details key={q.mentorId}>
   <summary>{t('Сменить наставника','Тәлімгерді ауыстыру')}</summary>
   {others.length?<form className="stack" onSubmit={e=>{
    e.preventDefault()
    change('reassign',{mentorId:Number(textFrom(e.currentTarget).mentorId)},t('Ждём согласия нового наставника','Жаңа тәлімгердің келісімін күтеміз'))
   }}>
    <p>{t('Приём остановится до согласия нового наставника. Уже отправленные работы перейдут к нему после подтверждения.','Қабылдау жаңа тәлімгер келіскенше тоқтайды. Бұрын жіберілген жұмыстар келісім берілген соң оған өтеді.')}</p>
    <label>{t('Проверенные специалисты','Расталған мамандар')}<select required name="mentorId" defaultValue="">
     <option value="" disabled>{t('Выберите наставника','Тәлімгерді таңдаңыз')}</option>
     {others.map(m=><option value={m.id} key={m.id}>{m.name}</option>)}
    </select></label>
    <Primary busy={busy}>{t('Переназначить','Қайта тағайындау')}</Primary>
   </form>:<p>{t('Пока нет других проверенных специалистов из Елтоқ. Новый наставник может подать индивидуальную заявку из своего кабинета.','Елтоқта тексеруден өткен басқа маман әзірге жоқ. Жаңа тәлімгер өз кабинетінен жеке өтінім бере алады.')}</p>}
  </details>}
  <ErrorLine error={error}/>
 </article>
}

export function Organization(){
 const {state:{orgs,user,tasks},t}=useApp()
 const owned=tasks.filter(q=>q.ownerId===user?.id||q.mentorId===user?.id).reverse()
 const formTitle=t('Заявка на проверку','Тексеруге өтінім')
 return <section className="page stack">
  <div className="row"><h1>{t('Организация','Ұйым')}</h1><Refresh/></div>
  {orgs.map(org=><OrganizationInsights key={org.id} org={org}/>)}
  <div className={'split '+(orgs.length?'wide':'')}>
   <section className="stack">
    {orgs.length>0?<div className="row"><h2>{t('Мои задания','Тапсырмаларым')}</h2><a className="btn primary" href="#build"><Plus/>{t('Создать пробу','Сынақ жасау')}</a></div>:<><h2>{formTitle}</h2><Application/></>}
    {owned.map(q=><Consent key={q.id} q={q}/>)}
    {!!orgs.length&&!owned.length&&<p className="notice">{t('Можно подготовить первую пробу, пока администратор проверяет заявку. Конструктор поможет собрать учебную задачу из рабочей ситуации.','Әкімші өтінімді тексеріп жатқанда алғашқы сынақты дайындауға болады. Құрастырушы жұмыс жағдайынан оқу тапсырмасын жасауға көмектеседі.')}</p>}
   </section>
   <aside className="stack">
    {orgs.length>0&&<section className="stack paper"><h3>{t('Мои заявки','Өтінімдерім')}</h3>
     {orgs.map(org=><OrganizationStatus key={org.id} org={org}/>)}
     <details><summary>{t('Ещё одна заявка','Тағы бір өтінім')}</summary><Application/></details>
    </section>}
    <div className="orgGuide">
     <h3>{t('Как открыть приём','Қабылдауды қалай бастауға болады?')}</h3>
     {[
      t('Подайте заявку от организации или от своего имени. Администратор проверит вашу связь с Елтоқ.','Ұйым атынан немесе жеке өтінім беріңіз. Әкімші Елтоқпен байланысыңызды тексереді.'),
      t('Сохраните пробу и назначьте проверяющего. Администратор отдельно проверит содержание.','Сынақты сақтап, тексерушіні тағайындаңыз. Әкімші мазмұнды бөлек тексереді.'),
      t('Наставник открывает «Организацию» в своём кабинете, задаёт лимит, сроки и нажимает «Принять задание». Это нужно сделать, даже если вы проверяете сами.','Тәлімгер өз кабинетіндегі «Ұйым» бөлімінде шекті, мерзімдерді көрсетіп, «Тапсырманы қабылдау» түймесін басады. Өзіңіз тексерсеңіз де келісім қажет.')
     ].map((s,i)=><div key={i} className="step"><em>0{i+1}</em><p>{s}</p></div>)}
    </div>
    <a className="link" href="#mentor">{t('Очередь наставника','Тәлімгер кезегі')}<ArrowRight/></a>
   </aside>
  </div>
 </section>
}

type Template=Pick<Task,'context'|'skill'|'action'|'title'|'profession'|'prompt'|'result'|'criteria'|'example'|'followup'|'minutes'|'device'|'language'>
export function Builder({task}:{task?:Task}){
 const {t,lang,state:{orgs,user,mentors},notify,post}=useApp()
 const [draft,setDraft]=useState<Template|undefined>(task)
 const [orgId,selectOrg]=useState(task?.orgId??orgs[0]?.id)
 const [language,selectLanguage]=useState<Lang>(task?.language==='kk'?'kk':task?.language==='ru'?'ru':lang)
 const [step,setStep]=useState(task?2:1)
 const {run,error,busy,setError}=useAction()
 const org=orgs.find(o=>o.id===orgId)
 const orgLink=<Back to="org">{t('Организация','Ұйым')}</Back>
 useEffect(()=>{window.scrollTo({top:0})},[step])
 if(!org||task&&task.ownerId!==user?.id)return <div className="page">{orgLink}<Empty title={t('Сначала подайте заявку','Алдымен өтінім беріңіз')}>{orgLink}</Empty></div>
 const others=org.status==='verified'?mentors.filter(m=>m.id!==user?.id):[]
 const orgSelect=<label>{t('Организатор','Ұйымдастырушы')}
   <select name="orgId" value={orgId} disabled={!!task} onChange={e=>selectOrg(Number(e.target.value))}>
    {orgs.map(o=><option key={o.id} value={o.id}>{o.name}</option>)}
   </select>
 </label>
 const langSelect=<label>{t('Язык задания','Тапсырма тілі')}
  <select name="language" value={language} onChange={e=>selectLanguage(e.target.value as Lang)}><option value="ru">Русский</option><option value="kk">Қазақша</option></select>
 </label>
 return <section className="page stack">
  {orgLink}
  <div><div className="eyebrow dot">{step===1?t('01 / 02 · Местная практика','01 / 02 · Жергілікті тәжірибе'):t('02 / 02 · Редактор задания','02 / 02 · Тапсырманы өңдеу')}</div>
  <h1>{task?t('Изменить пробу','Сынақты өзгерту'):t('Конструктор пробы','Сынақ құрастырушы')}</h1></div>
  {!task&&<div hidden={step===2}>
   <div className="split wide">
    <form className="paper stack" onSubmit={e=>{
     e.preventDefault()
     const body=textFrom(e.currentTarget)
     run(async()=>{
      const template=await request<Template>('generate',language,body)
      setDraft(template);setStep(2)
     })
    }}>
     <div className="duo">{orgSelect}{langSelect}</div>
     <label>{t('Ситуация из практики в Елтоқ','Елтоқтағы жұмыс жағдайы')}
      <textarea required name="context" rows={4} maxLength={1200} placeholder={t('Например, до урока шесть минут. Нужно успеть подготовить класс.','Мысалы, сабаққа алты минут қалды. Сыныпты дайындау керек.')}/>
     </label>
     <label>{t('Какое решение вы принимаете?','Қандай шешім қабылдайсыз?')}
      <textarea required name="decision" maxLength={400} placeholder={t('Например, выбираю, в каком порядке готовить технику.','Мысалы, техниканы дайындау ретін таңдаймын.')}/>
     </label>
     <label>{t('Профессиональный навык','Кәсіби дағды')}<input required name="skill" maxLength={120} placeholder={t('Например, управление временем','Мысалы, уақытты басқару')}/></label>
     <label>{t('Что попробует ученик?','Оқушы не істеп көреді?')}
      <select required name="action" key={language} defaultValue="">
       <option disabled value="">{t('Выберите действие','Әрекет таңдаңыз')}</option>
       {[['Спланировать','Жоспарлау'],['Перевести','Аудару'],['Проверить','Тексеру'],['Объяснить','Түсіндіру'],['Выбрать решение','Шешім таңдау']].map(([ru,kk])=><option value={language==='ru'?ru:kk} key={ru}>{t(ru,kk)}</option>)}
      </select>
     </label>
     <ErrorLine error={error}/>
     <Primary busy={busy}>{t('Собрать заготовку','Үлгі құру')}</Primary>
    </form>
    <aside className="stack builderGuide">
     <TaskArt slug="teaching"/>
     <h2>{t('Из практики в учебную задачу','Тәжірибеден оқу тапсырмасына')}</h2>
     <p>{t('Опишите ситуацию на выбранном языке. По действию ученика подберём шаблон с примером, двумя критериями, вопросом и временем на работу.','Жағдайды таңдаған тілде сипаттаңыз. Оқушының әрекетіне қарай мысалы, екі өлшемі, сұрағы және орындау уақыты бар үлгі ұсынамыз.')}</p>
     <p className="notice">{t('Оставьте только учебные данные. Исключите реальные поручения, опасные действия, контакты и личную информацию.','Тек оқу деректерін қалдырыңыз. Нақты жұмысқа жұмсамаңыз, қауіпті әрекеттерді, байланыс және жеке деректерді қоспаңыз.')}</p>
    </aside>
   </div>
  </div>}
  {draft&&step===2&&<form className="stack" onSubmit={e=>{
   e.preventDefault()
   const {criterion1,criterion2,mentorId,minutes,...body}=textFrom(e.currentTarget)
   run(async()=>{
    await post('task',{...body,id:task?.id,orgId,mentorId:Number(mentorId),minutes:Number(minutes),criteria:[criterion1,criterion2]})
    notify(t('Черновик сохранён и передан на проверку','Нобай сақталып, тексеруге жіберілді'))
    go('org')
   })
  }}>
   <div className="split wide">
    <section className="paper stack">
     <h2>{t('Текст для ученика','Оқушыға арналған мәтін')}</h2>
     <label>{t('Название пробы','Сынақ атауы')}<input name="title" required maxLength={160} defaultValue={draft.title}/></label>
     <label>{t('Профессия','Мамандық')}<input name="profession" required maxLength={120} defaultValue={draft.profession} placeholder={t('Укажите профессию','Мамандықты көрсетіңіз')}/></label>
     <div className="duo">
      <label>{t('Навык','Дағды')}<input name="skill" required maxLength={120} defaultValue={draft.skill}/></label>
      <label>{t('Действие','Әрекет')}<input name="action" required maxLength={80} defaultValue={draft.action}/></label>
     </div>
     <label>{t('Ситуация','Жағдай')}<textarea name="context" required maxLength={1200} defaultValue={draft.context}/></label>
     <label>{t('Задание','Тапсырма')}<textarea name="prompt" required maxLength={3000} rows={5} defaultValue={draft.prompt}/></label>
     <label>{t('Учебный пример','Оқу мысалы')}<textarea name="example" required maxLength={600} defaultValue={draft.example}/></label>
     <label>{t('Вопрос с изменённым условием','Шарты өзгерген сұрақ')}<textarea name="followup" required maxLength={600} defaultValue={draft.followup}/></label>
     <label>{t('Результат и формат ответа','Нәтиже мен жауап пішімі')}<textarea name="result" required maxLength={600} defaultValue={draft.result}/></label>
    </section>
    <aside className="stack">
     <section className="paper stack">
      <h3>{t('Условия и проверка','Шарттар мен тексеру')}</h3>
      {orgSelect}{langSelect}
      <small>{t('Текст не переводится автоматически. Проверьте язык всех полей.','Мәтін автоматты түрде аударылмайды. Барлық өрістің тілін тексеріңіз.')}</small>
      <div className="duo">
       <label>{t('Устройство','Құрылғы')}<select name="device" defaultValue={draft.device}><option value="phone">{t('Телефон','Телефон')}</option><option value="pc">{t('Компьютер','Компьютер')}</option></select></label>
       <label>{t('Время, мин','Уақыт, мин')}<input type="number" min={1} max={120} name="minutes" required defaultValue={draft.minutes}/></label>
      </div>
      <small>{t('Один критерий для результата, второй — для обоснования. Опишите, что должно быть видно в ответе.','Бір өлшем нәтижеге, екіншісі негіздемеге арналсын. Жауаптан нені көру керегін сипаттаңыз.')}</small>
      {draft.criteria.map((s,i)=><label key={i}>{t('Критерий','Өлшем')} {i+1}<textarea name={'criterion'+(i+1)} maxLength={400} required defaultValue={s}/></label>)}
      <label>{t('Кто проверит работы?','Жұмысты кім тексереді?')}
       <select key={orgId} name="mentorId" defaultValue={task?.mentorId??user?.id} required>
        <option value={user?.id}>{t('Проверю самостоятельно','Өзім тексеремін')}</option>
        {others.map(m=><option key={m.id} value={m.id}>{m.name}</option>)}
       </select>
      </label>
      <small>{t('Выбранный наставник должен отдельно принять задание и указать сроки в разделе «Организация».','Таңдалған тәлімгер «Ұйым» бөлімінде тапсырманы бөлек қабылдап, мерзімдерін көрсетуі керек.')}</small>
     </section>
     {task&&<p className="notice">{t('После изменения понадобятся повторная проверка содержания и новое согласие наставника. Пробу с начатыми работами изменить нельзя.','Өзгерістен кейін мазмұн қайта тексеріліп, тәлімгер келісімін қайта беруі керек. Жұмыс басталған сынақты өзгертуге болмайды.')}</p>}
    </aside>
   </div>
   {!task&&<p className="muted">{t('Сохранение отправит текст на модерацию. Приём откроется после подтверждения заявки, одобрения задания и согласия наставника.','Сақтаған кезде мәтін тексеруге жіберіледі. Қабылдау өтінім расталып, тапсырма мақұлданып, тәлімгер келіскенде ашылады.')}</p>}
   <ErrorLine error={error}/>
   <div className="row">
    {task?<a className="back" href="#org">{t('Отменить изменения','Өзгерісті болдырмау')}</a>:<button className="back" type="button" disabled={busy} onClick={()=>{setError('');setStep(1)}}>{t('Начать заново из ситуации','Жағдайдан қайта бастау')}</button>}
    <Primary busy={busy}>{t('Сохранить черновик','Нобайды сақтау')}</Primary>
   </div>
  </form>}
 </section>
}
