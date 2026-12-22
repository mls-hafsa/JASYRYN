import {useState} from 'react'
import {UserRound, GraduationCap, LogOut, Eye, EyeOff} from 'lucide-react'
import {publicDemo, useApp, cabinet, go, useAction, ErrorLine, Primary, textFrom, Modal, Back, Pair} from './lib'

function Password({newPass=false}:{newPass?:boolean}){
 const {t}=useApp(), [visible,set]=useState(false)
 return <div><label htmlFor="password">{newPass?t('Новый пароль','Жаңа құпиясөз'):t('Пароль','Құпиясөз')}</label>
 <div className="password"><input type={visible?'text':'password'} id="password" name="password" required minLength={newPass?8:1} maxLength={128} autoComplete={newPass?'new-password':'current-password'}/>
 <button type="button" className="icon" aria-pressed={visible} aria-label={t('Показать пароль','Құпиясөзді көрсету')} onClick={()=>set(!visible)}>{visible?<EyeOff/>:<Eye/>}</button></div>
 {newPass&&<small>{t('От 8 символов, не только цифры.','Кемінде 8 таңба, тек цифрлар жарамайды.')}</small>}</div>
}
export function Login({mode,reset}:{mode:string,reset:{uid:string|null,token:string|null}}){
 const {post,state,t,returnTo,notify}=useApp(),{run,busy,error}=useAction()
 const reg=mode==='register',login=mode==='login',forgot=mode==='reset',confirm=mode==='reset-confirm'
 const organization=reg&&location.hash.endsWith('/organization')
 const [mentor,role]=useState(organization||location.hash.endsWith('/mentor')), [code,set]=useState('')
 const [inDemo,setDemo]=useState(false)
 const title=reg?t('Создать аккаунт','Тіркелу'):login?t('Вход','Кіру'):t('Восстановление доступа','Қолжетімділікті қалпына келтіру')
 function enterDemo(role:string){
  setDemo(true)
  run(async()=>{const s=await post('demo',{role,room:code.trim()});go((role==='student'&&returnTo)||cabinet(s.user))})
 }
 if(publicDemo)return <div className="page auth">
  <Back to={returnTo||'home'}>{t('Назад','Артқа')}</Back>
  <div className="split">
   <section className="stack">
    <div className="eyebrow dot">{t('Учебная пара','Оқу жұбы')}</div>
    <h1>{t('Вход без регистрации','Тіркелмей кіру')}</h1>
    <p>{t('Начни как ученик. После отправки можно сменить роль в кабинете или пригласить второго участника по коду.','Оқушы ретінде баста. Жіберген соң кабинетте рөліңді ауыстыр немесе код арқылы екінші қатысушыны шақыр.')}</p>
    <p>{t('Здесь нет настоящего наставника. Используй вымышленные данные. Доступ к паре действует 24 часа.','Мұнда нақты тәлімгер жоқ. Ойдан шығарылған деректерді қолдан. Жұпқа кіру 24 сағатқа жарамды.')}</p>
   </section>
   <aside className="paper stack accent">
    <h2>{t('Выбери роль','Рөлді таңда')}</h2>
    <button className="btn dark" disabled={busy} onClick={()=>enterDemo('student')}><UserRound/>{t('Войти как ученик','Оқушы ретінде кіру')}</button>
    <button className="btn" disabled={busy} onClick={()=>enterDemo('mentor')}><GraduationCap/>{t('Войти как наставник','Тәлімгер ретінде кіру')}</button>
    <label>{t('Код существующей пары','Бар жұптың коды')}<input autoComplete="off" placeholder={t('Необязательно','Міндетті емес')} maxLength={32} value={code} onChange={e=>set(e.target.value)}/></label>
    <small>{t('Без кода создаётся новая пара. Передай код только напарнику.','Кодсыз жаңа жұп құрылады. Кодты тек серіктесіңе бер.')}</small>
    <ErrorLine error={error}/>
   </aside>
  </div>
 </div>
 return <div className="page auth"><Back to={returnTo||'home'}>{t('Назад','Артқа')}</Back>
 <div className={'split '+(!state.demo||!login?'solo':'')}>
 <form className="stack paper" onSubmit={e=>{
  e.preventDefault();setDemo(false);const body=textFrom(e.currentTarget)
  run(async()=>{
   const s=await post(mode,{...body,...reg?{role:mentor?'mentor':'student'}:{},...confirm?reset:{}})
   if(forgot||confirm){
    notify(forgot?t('Если аккаунт существует, проверь почту','Аккаунтың болса, поштаңды тексер'):t('Пароль изменён','Құпиясөз өзгерді'));go('login')
   }else go(organization&&s.user?.role==='mentor'?'org/apply':(s.user?.role==='student'&&returnTo)||cabinet(s.user))
  })
 }}>
 <h1>{title}</h1>
 {organization&&mentor&&<small>{t('Создай аккаунт специалиста. После регистрации можно подать заявку от имени организации.','Маманның тіркелгісін жаса. Тіркелген соң ұйым атынан өтінім бере аласың.')}</small>}
 {reg&&<><div className="tabs"><button type="button" aria-pressed={!mentor} onClick={()=>role(false)}>{t('Ученик','Оқушы')}</button><button type="button" aria-pressed={mentor} onClick={()=>role(true)}>{t('Специалист','Маман')}</button></div>
 {mentor?<label>{t('Имя специалиста','Маманның аты')}<input name="name" maxLength={80} required/></label>:<small>{t('Наставник увидит только псевдоним. Не пиши имя и контакты в ответах.','Тәлімгер тек бүркеншік атыңды көреді. Жауаптарға аты-жөніңді, байланыс деректеріңді жазба.')}</small>}</>}
 {!confirm&&<label>{t('Электронная почта','Электрондық пошта')}<input type="email" name="email" autoComplete="email" required maxLength={254}/></label>}
 {!forgot&&<Password newPass={!login}/>}
 {login&&<a className="link" href="#reset">{t('Забыли пароль?','Құпиясөзді ұмыттың ба?')}</a>}
 {!inDemo&&<ErrorLine error={error}/>}<Primary busy={busy}>{login?t('Войти','Кіру'):reg?t('Зарегистрироваться','Тіркелу'):forgot?t('Запросить письмо','Хат сұрату'):t('Сохранить пароль','Құпиясөзді сақтау')}</Primary>
 <a href={login?'#register':'#login'} className="link">{login?t('Создать аккаунт','Тіркелу'):t('Войти в аккаунт','Аккаунтқа кіру')}</a>
 </form>
 {state.demo&&login&&<aside className="stack paper accent">
 <h2>{t('Демо без регистрации','Тіркеусіз демо')}</h2><p>{t('Попробуй обе роли в отдельной учебной паре. По умолчанию создаётся новая пара. Сменить роль можно в кабинете.','Жеке оқу жұбында екі рөлді де сына. Әдепкіде жаңа жұп құрылады. Рөлді кабинетте ауыстыра аласың.')}</p>
 <button className="btn dark" disabled={busy} onClick={()=>enterDemo('student')}><UserRound/>{t('Войти как ученик','Оқушы ретінде кіру')}</button><button className="btn" disabled={busy} onClick={()=>enterDemo('mentor')}><GraduationCap/>{t('Войти как наставник','Тәлімгер ретінде кіру')}</button>
 <label>{t('Код существующей пары','Бар жұптың коды')}<input placeholder={t('Необязательно','Міндетті емес')} autoComplete="off" maxLength={200} value={code} onChange={e=>set(e.target.value)}/></label>
 {inDemo&&<ErrorLine error={error}/>}
 <small>{t('Только вымышленные учебные данные. Код пары понадобится для повторного входа после выхода.','Тек ойдан шығарылған оқу деректерін пайдалан. Жүйеден шыққаннан кейін қайта кіру үшін жұптың коды қажет.')}</small>
 </aside>}
 </div></div>
}
export function Settings(){
 const {t,state:{user},post}=useApp(),[deleting,set]=useState(false),{run,busy,error}=useAction()
 if(!user)return null
 const exit=(p:string,payload?:object)=>run(async()=>{await post(p,payload);go('home')})
 return <div className="page narrow stack"><Back to={cabinet(user)}>{t('Мой кабинет','Кабинетім')}</Back><h1>{t('Настройки','Баптаулар')}</h1>
 <Pair/><section className="paper stack"><h3>{user.sandbox?t('Учебный аккаунт','Оқу аккаунты'):user.email}</h3>
 <p>{t('На общем компьютере обязательно выйди после работы. Сеанс и локальные ответы будут удалены с устройства.','Ортақ компьютерде жұмыстан кейін жүйеден шық. Сеанс пен жергілікті жауаптар құрылғыдан жойылады.')}</p>
 <button className="btn dark" disabled={busy} onClick={()=>exit('logout')}><LogOut/>{t('Выйти','Шығу')}</button>
 {publicDemo&&<button className="link" onClick={()=>set(true)}>{t('Удалить учебную пару','Оқу жұбын жою')}</button>}
 {!user.sandbox&&<><button className="btn" disabled={busy} onClick={()=>exit('logout-all')}>{t('Выйти на всех устройствах','Барлық құрылғылардан шығу')}</button>
 <button className="link" onClick={()=>set(true)}>{t('Удалить аккаунт','Аккаунтты жою')}</button></>}
 {!deleting&&<ErrorLine error={error}/>}</section>
 {deleting&&publicDemo&&<Modal title={t('Удалить учебную пару?','Оқу жұбын жоямыз ба?')} close={()=>set(false)}><p>{t('Работы и разборы исчезнут у обоих участников. Действие необратимо.','Жұмыстар мен пікірлер екі қатысушыда да жойылады. Бұл әрекетті қайтару мүмкін емес.')}</p><ErrorLine error={error}/><button className="btn dark" disabled={busy} onClick={()=>exit('delete-account')}>{t('Подтвердить удаление','Жоюды растау')}</button></Modal>}
 {deleting&&!publicDemo&&<Modal title={t('Удалить аккаунт?','Аккаунтты жою керек пе?')} close={()=>set(false)}><form className="stack" onSubmit={e=>{e.preventDefault();exit('delete-account',textFrom(e.currentTarget))}}>
 <p>{t('Доступ будет потерян. Это действие нельзя отменить.','Қолжетімділік жойылады. Әрекетті кері қайтаруға болмайды.')}</p><Password/><ErrorLine error={error}/><Primary busy={busy}>{t('Подтвердить удаление','Жоюды растау')}</Primary></form></Modal>}
 </div>
}
