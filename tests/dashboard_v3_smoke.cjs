// Exercise actual embedded JS on a mock DOM/canvas; NOT proof of visual browser rendering.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const input=process.argv[2]||'results/v3/dashboard.html';
const src=fs.readFileSync(input,'utf8').split('<script>')[1].split('</script>')[0];
const ctx=new Proxy({}, {get:(o,k)=>o[k]??(()=>{}),set:(o,k,v)=>(o[k]=v,true)});
class E{constructor(){this.children=[];this.value='';this.checked=true;this.listeners={};this.style={};this.textContent='';this.classList={add(){},remove(){},toggle(){}}}append(...c){this.children.push(...c)}prepend(...c){this.children.unshift(...c)}replaceChildren(...c){this.children=c}addEventListener(k,f){this.listeners[k]=f}getContext(){return ctx}getBoundingClientRect(){return {width:1000,height:565,left:0,top:0}}setPointerCapture(){}}
const els=new Map(),document={getElementById:k=>{if(!els.has(k))els.set(k,new E());return els.get(k)},createElement:()=>new E()};
for(const [k,v] of [['mode','motorcar'],['algorithm','astar'],['issueFilter','topology_review']])document.getElementById(k).value=v;
const env={document,window:{addEventListener(){}},devicePixelRatio:1,console,performance,Math,Number};vm.createContext(env);vm.runInContext(src,env);
const result=vm.runInContext(`(()=>{
let checked=0;
for(let mode of ['motorcar','motorcycle','foot']){
 $('mode').value=mode;
 for(let c of named){
  $('preset').value=c.id; applyPreset();
  for(let alg of ['astar','dijkstra']){
   $('algorithm').value=alg;run();
   let exp=D.named_results.find(x=>x.scope==='buffer'&&x.slot==='midday'&&x.mode===mode&&x.case===c.id);
   if(route.status!==exp.status||route.status==='reachable'&&Math.abs(route.distance-exp.distance_m)>.002)throw Error('Mismatch '+mode+' '+c.id+' '+alg);
   checked++;
  }
 }
}
$('mode').value='motorcar';$('algorithm').value='astar';$('preset').value='SW-SE-05';applyPreset();fit(buf);
setPick('start');let p=project(currentGraph().nodes[start]);map.listeners.pointerdown({clientX:p[0],clientY:p[1],pointerId:1});map.listeners.pointerup({clientX:p[0],clientY:p[1]});
setPick('end');p=project(currentGraph().nodes[end]);map.listeners.pointerdown({clientX:p[0],clientY:p[1],pointerId:1});map.listeners.pointerup({clientX:p[0],clientY:p[1]});run();
if(Math.abs(route.distance-2209.226)>.002)throw Error('Map endpoint pick mismatch');
$('context').checked=false;draw();$('context').checked=true;draw();$('issueFilter').value='ward';draw();$('fitWard').onclick();$('fitBuffer').onclick();$('plus').onclick();$('minus').onclick();
return {python_js_named_algorithm_comparisons:checked,custom_map_endpoint_handler_checks:2,filter_and_viewport_handlers:'passed',actual_browser_render:'not tested'};
})()`,env);assert.equal(result.python_js_named_algorithm_comparisons,30);console.log(JSON.stringify(result,null,2));
