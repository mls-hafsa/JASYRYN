import {createRoot} from 'react-dom/client'
import {useState,useEffect,useRef} from 'react'
import {ArrowUpRight, Menu, X, LoaderCircle, LogIn, UserRound, Settings2, LogOut, MapPin} from 'lucide-react'
import {publicDemo,sessionKey,AppContext, request, i18n, cabinet, go, Empty, type State,type Lang} from './lib'
import {Home,Catalog,Matching,How} from './Explore'
import {Login,Settings} from './Login'
import {Student,Workspace,TaskView,clearDrafts,returnKey} from './Student'
import {Mentor,Organization,Builder} from './Mentor'
import '@fontsource-variable/literata'
import '@fontsource-variable/literata/wght-italic.css'
import '@fontsource-variable/golos-text'
import './style.css'
import './explore.css'
import './workspace.css'

const url=new URL(location.href)
const accountActions=['login','register','logout','logout-all','delete-account','demo','reset-confirm']
// Cookies span tabs, whereas the guest editor uses per-tab storage.
// Only a random invalidation marker is shared. No user, room or draft is persisted here.
const marker='jy-session-change'
function syncTab(){
  const current=localStorage.getItem(marker)||''
  if((sessionStorage.getItem(marker)||'')===current)return false
  clearDrafts()
  if(publicDemo)sessionStorage.removeItem(sessionKey)
  sessionStorage.setItem(marker,current)
  return true
}
syncTab()
export const resetData={uid:url.searchParams.get('uid'),token:url.searchParams.get('token')}
if(resetData.uid&&resetData.token) history.replaceState(null,'',location.pathname+'#reset-confirm')
function Logo(){
  return <a href="#home" className="wordmark" aria-label="JASYRYN"><img alt="" src="/brand.svg" width="40" height="40"/>JASYRYN</a>
}
function App(){
  const [lang,setLang]=useState<Lang>(localStorage.getItem('jy-locale')==='kk'?'kk':'ru')
  const [state,setState]=useState<State|null>(null), [loading,setLoading]=useState(false)
  const [err,setErr]=useState(''), [toast,notify]=useState(''), [menu,open]=useState(false)
  const [returnTo,back]=useState(()=>sessionStorage.getItem(returnKey)||''),[route,setRoute]=useState(location.hash.slice(1)||'home')
  const [page,strId]=route.split('/'),id=Number(strId),serial=useRef(0)
  const menuButton=useRef<HTMLButtonElement>(null), navBar=useRef<HTMLElement>(null)
  const t=i18n(lang), user=state?.user, generation=useRef(0)
  const mentor=user?.role==='mentor'
  const auth=(path=route)=>{sessionStorage.setItem(returnKey,path);back(path);go('login')}
  const setData=(s:State)=>{
    if(state?.user&&s.user?.id!==state.user.id)clearDrafts()
    setState(s);setErr('')
  }
  async function refresh(next=lang){
    const n=++serial.current
    const s=await request<State>('state',next)
    if(n===serial.current){
      setData(s);setLang(next);localStorage.setItem('jy-locale',next)
      if(next!==lang)notify('')
    }
  }
  async function load(next=lang){
    setLoading(true)
    try{await refresh(next)}catch(e){state?notify((e as Error).message):setErr((e as Error).message)}
    finally{setLoading(false)}
  }
  async function post(path:string,body={}){
    const n=++serial.current, epoch=generation.current
    const s=await request<State>(path,lang,body)
    if(epoch!==generation.current)throw Error(t('Сеанс изменился.','Сеанс өзгерді.'))
    if(accountActions.includes(path)){
      serial.current++
      generation.current++
      // A student signing in from a guest editor inherits only this tab's work.
      if(!s.user||s.user.role!=='student'||user)clearDrafts()
      const stamp=crypto.getRandomValues(new Uint32Array(3)).join('-')
      sessionStorage.setItem(marker,stamp)
      localStorage.setItem(marker,stamp)
      sessionStorage.removeItem(returnKey)
      back('');open(false);notify('');setData(s)
    }else if(n===serial.current)setData(s)
    return s
  }
  useEffect(()=>{
    load()
    const navigate=()=>{setRoute(location.hash.slice(1)||'home');open(false);window.scrollTo({top:0})}
    const checkSession=()=>{
      if(!syncTab())return
      generation.current++;serial.current++
      setState(null);back('');notify('');open(false)
      history.replaceState(null,'',location.pathname+'#home')
      location.reload()
    }
    const restore=(e:PageTransitionEvent)=>{checkSession();if(e.persisted)location.reload()}
    const shared=(e:StorageEvent)=>{if(e.key===marker)checkSession()}
    window.addEventListener('hashchange',navigate);window.addEventListener('pageshow',restore)
    window.addEventListener('storage',shared);document.addEventListener('visibilitychange',checkSession)
    return ()=>{
      window.removeEventListener('hashchange',navigate);window.removeEventListener('pageshow',restore)
      window.removeEventListener('storage',shared);document.removeEventListener('visibilitychange',checkSession)
    }
  },[])
  useEffect(()=>{
    if(!menu)return
    const nav=navBar.current!
    nav.querySelector('a')?.focus()
    const escape=(e:KeyboardEvent)=>{
      if(e.key==='Escape'){open(false);menuButton.current?.focus()}
    }
    const outside=(e:Event)=>{
      if(!nav.contains(e.target as Node)&&!menuButton.current?.contains(e.target as Node))open(false)
    }
    window.addEventListener('keydown',escape)
    document.addEventListener('pointerdown',outside)
    document.addEventListener('focusin',outside)
    return ()=>{
      window.removeEventListener('keydown',escape)
      document.removeEventListener('pointerdown',outside)
      document.removeEventListener('focusin',outside)
    }
  },[menu])
  useEffect(()=>{if(toast){const id=setTimeout(()=>notify(''),4500);return ()=>clearTimeout(id)}},[toast])
  useEffect(()=>{document.documentElement.lang=lang;document.title='JASYRYN · '+(document.querySelector('h1')?.textContent||t('Профессиональные пробы','Кәсіби сынақтар'))},[lang,route,!!state])
  if(!state)return <main className="initial stack"><Logo/>{err?<><p role="alert">{err}</p><button className="btn" disabled={loading} onClick={()=>load()}>{loading&&<LoaderCircle className="spin"/>}{t('Попробовать снова','Қайталау')}</button></>:<div role="status"><LoaderCircle className="spin"/> {t('Загружаем пробы…','Сынақтар жүктелуде…')}</div>}</main>
  const nav=mentor?[['mentor',t('Очередь','Кезек')],...user.sandbox?[]:[['org',t('Организация','Ұйым')]],['how',t('Как это работает','Қалай жұмыс істейді')]]:[['home',t('Главная','Басты бет')],['catalog',t('Каталог проб','Сынақтар каталогы')],['how',t('Как это работает','Қалай жұмыс істейді')]]
  const task=state.tasks.find(q=>q.id===id)
  const work=state.works.find(w=>w.taskId===id)
  function body(){
    if(['login','register','reset','reset-confirm'].includes(page)&&(!user||page==='reset-confirm'))return <Login mode={page} reset={resetData}/>
    if(page==='home')return <Home/>
    if(page==='how')return <How/>
    if(page==='catalog')return <Catalog/>
    if(page==='match')return <Matching byAction={strId!=='profession'}/>
    if(page==='task'&&task)return <TaskView task={task}/>
    if(page==='workspace'&&(task||work))return <Workspace task={task} work={work}/>
    if(page==='task'||page==='workspace')return <section className="page"><Empty title={t('Проба сейчас недоступна','Сынақ қазір қолжетімсіз')}/></section>
    if(!user)return <Login mode="login" reset={resetData}/>
    if(page==='settings')return <Settings/>
    if(['login','register','reset'].includes(page))return <Settings/>
    if(user.role==='admin')return <Empty title={t('Администрирование','Әкімшілік')}><a className="btn" href="/admin/">{t('Открыть панель','Тақтаны ашу')}</a></Empty>
    if(page==='dashboard'&&!mentor)return <Student/>
    if(page==='mentor'&&mentor)return <Mentor/>
    if(page==='org'&&mentor&&!user.sandbox)return <Organization/>
    if(page==='build'&&mentor&&!user.sandbox&&(!strId||task))return <Builder task={task}/>
    return <Empty title={t('Страница недоступна','Бет қолжетімсіз')}/>
  }
  return <AppContext.Provider value={{state,lang,t,post,auth,notify,returnTo,refresh}}>
    <header><div className="wrap header">
      <Logo/>
      <nav aria-label={t('Основное меню','Басты мәзір')} ref={navBar} id="primary-nav" className={menu?'shown':''}>{nav.map(([p,label])=><a key={p} aria-current={p===page?'page':undefined} onClick={()=>open(false)} href={'#'+p}>{label}</a>)}
       {user&&<><a href="#settings" onClick={()=>open(false)}><Settings2/>{t('Настройки','Баптаулар')}</a><button onClick={()=>post('logout').then(()=>{open(false);go('home')}).catch(e=>notify(e.message))}><LogOut/>{t('Выйти','Шығу')}</button></>}
      </nav>
      <div className="utilities">
        <div className="langs" role="group" aria-label={t('Язык интерфейса','Интерфейс тілі')}>{(['ru','kk'] as const).map(l=><button key={l} lang={l} aria-label={l==='ru'?'РУС':'ҚАЗ'} aria-pressed={l===lang} onClick={()=>{if(lang!==l)load(l)}} disabled={loading}>{l==='ru'?'РУС':'ҚАЗ'}</button>)}</div>
        {user?<><a className="btn dark slim" href={'#'+cabinet(user)} aria-label={t('Мой кабинет','Менің кабинетім')}><UserRound/><span>{mentor?t('Наставник','Тәлімгер'):t('Мои пробы','Сынақтарым')}</span></a><a className="icon settings" href="#settings" aria-label={t('Настройки','Баптаулар')}><Settings2/></a></>:<button className="btn dark slim" onClick={()=>auth(['task','workspace'].includes(page)?route:'')}>{t('Войти','Кіру')}<LogIn/></button>}
        <button ref={menuButton} aria-controls="primary-nav" aria-label={t('Меню','Мәзір')} className="icon toggle" aria-expanded={menu} onClick={()=>open(!menu)}>{menu?<X/>:<Menu/>}</button>
      </div>
    </div></header>
    <main className={'wrap '+page} key={(page==='match'?page:route)+'-'+(user?.id||0)}>
      {state.demo&&page!=='home'&&<div className="demoLine"><span className="eyebrow dot">{t('Демо','Демо')}</span>{t('Учебный режим без связи с реальным специалистом','Нақты маманмен байланыссыз оқу режимі')}</div>}
      {body()}
    </main>
    <footer className="wrap row"><Logo/><span><MapPin/> {t('Елтоқ, Акмолинская область','Елтоқ, Ақмола облысы')}</span><a className="link" href={user?'#settings':publicDemo?'#login':'#register/mentor'}>{user?t('Мой аккаунт','Аккаунтым'):publicDemo?t('Выбрать учебную роль','Оқу рөлін таңдау'):t('Стать наставником','Тәлімгер болу')}<ArrowUpRight/></a></footer>
    {toast&&<div role="status" className="toast" onClick={()=>notify('')}>{toast}</div>}
  </AppContext.Provider>
}
createRoot(document.getElementById('root')!).render(<App/>)
