const fs=require('fs'), vm=require('vm'), assert=require('assert');
const src=fs.readFileSync(process.argv[2],'utf8').split('<script>')[1].split('</script>')[0];
const context=new Proxy({}, {get:(o,k)=>o[k]??(()=>{}), set:(o,k,v)=>(o[k]=v,true)});
class E {
 constructor(){this.children=[];this.value='';this.checked=true;this.listeners={};this.textContent=''}
 append(...c){this.children.push(...c)} replaceChildren(){this.children=[]}
 addEventListener(k,fn){this.listeners[k]=fn}
 getContext(){return context} getBoundingClientRect(){return {width:850,height:440,left:0,top:0}}
 setPointerCapture(){}
}
const els=new Map(); const document={getElementById:k=>{if(!els.has(k))els.set(k,new E());return els.get(k)},createElement:()=>new E()};
const env={document,window:{addEventListener(){}},devicePixelRatio:1,console,Math,Number};
vm.createContext(env);vm.runInContext(src,env);
assert.equal(els.get('metrics').children.length,5);
assert(els.get('issues').children.length>0);
els.get('sev').value='error';els.get('sev').listeners.change();
const errorCount=vm.runInContext('R.error_count',env);
assert(els.get('count').textContent.includes(errorCount.toLocaleString('en-US')+' issues'));
if(errorCount===0){els.get('sev').value='warning';els.get('sev').listeners.change();}
assert(els.get('issues').children[0].onclick);
els.get('issues').children[0].onclick();assert(els.get('detail').textContent.includes('QA-'));
els.get('zoomIn').onclick();els.get('reset').onclick();
console.log('Dashboard script smoke test: metrics, list filter, selection and zoom handlers passed (mock DOM/canvas).');
