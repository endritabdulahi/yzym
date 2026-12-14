(function(root) {
const {dot}=typeof require==="function"?require("./model.js"):root.Tiny;
const patterns={FLY_SQUARE:/\b(square|box)\b/,FLY_TRIANGLE:/\b(triangle|triangular)\b/,PATROL:/\b(patrol|pace|walk)\b/,STAND:/\b(stand|hold|wait|stay)\b/};
function clean(input){return input.toLowerCase().trim().replace(/[.!?]+$/,"").replace(/\s+/g," ");}
function admissible(s){return s.length>0 && s.length<=80 && /^[a-z ]+$/.test(s) && !/\b(no|never|not|stop|and then|instead|or)\b/.test(s);}
function baseline(input){
 const s=clean(input), hits=Object.keys(patterns).filter(k=>patterns[k].test(s));
 return admissible(s)&&hits.length===1?hits[0]:"REJECT";
}
function build(encoder,examples){
 return Object.entries(examples).flatMap(([action,items])=>items.map(s=>({action,vector:Array.from(encoder.encode(s))})));
}
function predict(encoder,bank,input){
 const s=clean(input);
 if(!admissible(s)) return {action:"REJECT",reason:"input guard"};
 const vector=encoder.encode(s), scores={};
 for(const e of bank) scores[e.action]=Math.max(scores[e.action]??-1,dot(vector,e.vector));
 const [[action,score],[,second]]=Object.entries(scores).sort((a,b)=>b[1]-a[1]);
 return {action:score>=0.82 && score-second>=0.004?action:"REJECT",score,margin:score-second};
}
const api={baseline,build,predict};
if(typeof module!=="undefined")module.exports=api;else root.Router=api;
})(globalThis);
