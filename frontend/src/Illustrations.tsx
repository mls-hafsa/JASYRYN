import type {ReactNode} from 'react'

// Each still life uses the same inks as the landscape on the home page.
const dark='#133f36', gold='#e5ae59', ivory='#fff8e0', jade='#38836e', blue='#427587'
const drawings:Record<string,ReactNode>={
 bell:<>
  <path fill={dark} d="M62 90l7-65h86l-6 65z"/>
  <path fill={ivory} d="M68 84l6-53h75l-6 53z"/>
  <path fill={jade} d="M67 89h94l11 10H50z"/>
  <path fill={dark} d="M50 99h122l-3 4H53z"/>
  <path strokeWidth="3" stroke={jade} d="m92 49-10 8 9 7m24-15 9 7-10 8m-6-21-10 28"/>
  <path stroke={gold} d="M134 70h-16"/>
  <g transform="rotate(9 168 72)">
   <path strokeWidth="4" d="m146 102 7-15m37 15-8-15m-35-42 12 12m31-14-12 15"/>
   <path fill={gold} d="M134 54q-1-24 23-18Zm45-18q24-6 24 17Z"/>
   <circle fill={gold} cx="168" cy="71" r="30"/>
   <circle fill={ivory} cx="168" cy="71" r="24"/>
   <path strokeWidth="2.8" d="M168 55v16l12 7"/>
   <path d="M148 71h2m37 0h2m-21 18v2"/>
   <circle fill={dark} cx="168" cy="71" r="2"/>
  </g>
 </>,
 translation:<>
  <g transform="rotate(-8 108 54)">
   <path fill={blue} d="M62 22h78q8 0 8 8v42q0 8-8 8H91l-19 14V80H62q-8 0-8-8V30q0-8 8-8Z"/>
   <path stroke={ivory} fill="none" strokeWidth="4" d="m84 65 13-32 13 32M89 54h16"/>
  </g>
  <g transform="rotate(7 165 72)">
   <path fill={ivory} d="M135 40h64q7 0 7 8v37q0 7-7 7h-9v14l-20-14h-35q-8 0-8-7V48q0-8 8-8Z"/>
   <path d="M153 55q5-5 12-5c21 0 21 32 0 32q-13 0-13-15h27" fill="none" strokeWidth="4"/>
  </g>
  <path strokeWidth="3" d="M164 21q23-5 33 12l-2-10m2 10-11-1M112 103q-16 6-22-10l-2 9m2-9 9 2" fill="none"/>
 </>,
 law:<>
  <path d="M80 40 61 76m19-36 19 36m81-36-19 36m19-36 19 36" fill="none"/>
  <path d="M55 75h50c-2 23-48 23-50 0ZM155 75h50c-2 23-48 23-50 0Z" fill={gold}/>
  <path d="M126 96V39h8v57M71 42q11-6 23-8l36-5 36 5q12 2 23 8l-1 4q-21-8-58-8t-58 8Z" fill={dark}/>
  <path d="M120 87h20v6h-20zm-17 11h54v7h-54z" fill={dark}/>
  <path d="M110 92h40v6h-40z" fill={gold}/>
  <circle cx="130" cy="34" r="8" fill={gold}/><path d="m130 12 5 8-5 6-5-6Z" fill={gold}/>
 </>,
 teaching:<>
  <path fill={gold} d="M69 104V59h45v45Z"/>
  <circle cx="91.5" cy="38" r="21" fill="#cd704a"/>
  <path fill={jade} d="M114 104V70a27 27 0 0 1 54 0v34h-17V76a10 10 0 0 0-20 0v28Z"/>
  <path fill={ivory} d="M168 104V64h34v40Z"/>
  <path fill={dark} d="m162 64 23-33 23 33Z"/>
  <path fill="none" d="M79 68h25v27H79zM117 71a24 24 0 0 1 48 0M178 84h14m-7-7v14"/>
  <path stroke={ivory} d="M79 41q-2-11 10-15"/>
 </>,
 data:<>
  <path fill={ivory} d="M61 23h136v79H61z"/>
  <path fill={jade} d="M61 23h136v12H61zM81 88V72h16v16zm50 0V57h16v31z"/>
  <path fill={gold} d="M106 88V63h16v25zm50 0V46h16v42z"/>
  <path fill="none" d="m78 61 33-13 21 1 31-10"/>
  <circle cx="168" cy="73" r="23" strokeWidth="5" fill="#fff8e0" fillOpacity=".54"/>
  <path d="m184 90 18 17" strokeWidth="8"/>
 </>,
 design:<>
  <g transform="rotate(-12 120 60)">
   <path fill="#cd704a" d="M72 22h80v76H72z"/>
   <circle cx="112" cy="52" r="20" fill={gold}/>
   <path d="M84 84h55m-55 6h37"/>
  </g>
  <g transform="rotate(9 156 68)">
   <path fill={ivory} d="M128 14h60v87h-60Z"/>
   <path fill={jade} d="M136 24h44v44h-44Z"/>
   <circle cx="158" cy="46" r="17" fill={gold}/>
   <path d="M136 80h43m-43 9h25"/>
  </g>
 </>,
 backend:<>
  {[20,49,78].map(y=><g key={y} transform={'translate(78 '+y+')'}>
   <rect width="104" height="25" rx="5" fill={blue}/>
   <circle cx="14" cy="12" r="5" fill={gold}/>
   <path d="M70 10h21m-21 6h21" stroke={ivory}/>
  </g>)}
 </>,
 logistics:<>
  <path fill={jade} d="M46 34h103v55H46Z"/>
  <path fill={gold} d="M149 51h30l22 24v14h-52Z"/>
  <path fill={ivory} d="M158 58h17l13 15h-30Z"/>
  <path stroke={ivory} fill="none" strokeWidth="3" d="M72 61h50m-12-12 12 12-12 12"/>
  {[78,174].map(x=><g key={x}><circle cx={x} cy="91" r="13" fill={dark}/><circle cx={x} cy="91" r="6" fill={ivory}/></g>)}
 </>,
 agriculture:<>
  <path fill={gold} d="M99 64h62l-8 40h-46Z"/>
  <path fill={jade} d="M130 58Q83 58 78 20q52 2 52 38Zm0-13q8-33 54-30-9 35-54 30Z"/>
  <path d="M99 36q33 12 31 30 1-25 35-40" fill="none"/>
  <path fill="#cb7549" d="M94 63h72v11H94z"/>
 </>,
 engineering:<>
  <path fill={gold} fillRule="evenodd" d="M68 104V18l100 86Zm16-17V53l40 34Z"/>
  <path d="M78 104v-7m14 7v-7m14 7v-7m14 7v-7m14 7v-7"/>
  <path strokeWidth="7" fill="none" d="m130 96 36-63 31 63"/>
  <circle fill={ivory} cx="166" cy="32" r="11"/><path d="M133 73h66"/>
 </>,
 ecology:<>
  <circle cx="146" cy="49" r="33" fill={gold}/>
  <path fill={jade} d="m58 99 52-72 58 72Z"/>
  <path fill={ivory} d="m88 58 22-31 24 30-18-5-7 7-9-8Z"/>
  <path fill={dark} d="m113 99 44-54 47 54Z"/>
  <path d="m169 56 11-26 10 26h-4l10 22h-10l12 21h-36l11-21h-9l10-22Z" fill="#669974"/>
 </>,
 journalism:<>
  <path fill={ivory} d="M74 20h110v78H90q-16 0-16-16Z"/>
  <path fill={gold} d="M74 45H58v39q0 14 16 14h12q-12 0-12-14Z"/>
  <path fill={jade} d="M86 49h40v32H86z"/>
  <path strokeWidth="4" d="M87 35h82"/>
  <path d="M137 50h32m-32 10h32m-32 10h32m-32 10h32"/>
 </>
}
export function TaskArt({slug,size}:{slug:string,size?:number}){
 const art=Object.hasOwn(drawings,slug)?drawings[slug]:drawings.journalism
 return <span aria-hidden="true" className={'taskArt '+(Object.hasOwn(drawings,slug)?slug:'custom')} style={size?{width:size,height:size}:undefined}>
  <svg viewBox={size?'35 0 190 120':'0 0 260 120'} fill="none" stroke={dark} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round">
   {!size&&<g stroke="currentColor" opacity=".46" strokeWidth=".85">
    <circle cx="130" cy="61" r="74"/><circle cx="130" cy="61" r="82" strokeDasharray="1 5"/>
    <path d="M-90 103h440M26 64h12m-6-6v12m187-37h16m-8-8v16"/>
   </g>}
   <ellipse cx="129" cy="104" rx="77" ry="5" stroke="none" fill={dark} opacity=".17"/>
   {art}
  </svg>
 </span>
}
