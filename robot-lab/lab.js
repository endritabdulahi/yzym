// Node CLI. The browser uses the same encoder, memory bank and decision rule.
const fs=require("node:fs"), path=require("node:path"), os=require("node:os");
const {Encoder}=require("./model.js"), router=require("./router.js");
const file=n=>path.join(__dirname,n);
function bytes(n){return Uint8Array.from(fs.readFileSync(file(n))).buffer;}
const encoder=new Encoder(bytes("model/stories260K.bin"),bytes("model/tok512.bin"));
const read=n=>JSON.parse(fs.readFileSync(file(n),"utf8"));
const save=(n,obj)=>fs.writeFileSync(file(n),JSON.stringify(obj,null,2)+"\n");
const [mode,target,...words]=process.argv.slice(2);
if(mode==="build"){
 save("bank.json",router.build(encoder,read("commands.json")));
}else if(mode==="evaluate"){
 const bank=read("bank.json"), rows=[];
 router.predict(encoder,bank,"warm up"); router.baseline("warm up");
 for(const [expected,phrases] of Object.entries(read("test-set.json"))) for(const phrase of phrases){
   const start=performance.now(), {action}=router.predict(encoder,bank,phrase);
   const mid=performance.now(), baseline=router.baseline(phrase);
   rows.push({phrase,expected,model:action,baseline,model_ms:mid-start,baseline_ms:performance.now()-mid});
 }
 const result={cpu:os.cpus()[0].model,node:process.version,modelCorrect:rows.filter(r=>r.model===r.expected).length,
 baselineCorrect:rows.filter(r=>r.baseline===r.expected).length,rows};
 save("results.json",result);
 console.log(result.modelCorrect,result.baselineCorrect,"out of",rows.length);
}else if(mode==="command" && ["drone","ring"].includes(target) && words.length){
 const phrase=words.join(" "), guess=router.predict(encoder,read("bank.json"),phrase);
 const allowed=target==="drone"?["FLY_SQUARE","FLY_TRIANGLE"]:["PATROL","STAND"];
 const command={phrase,action:allowed.includes(guess.action)?guess.action:"REJECT"};
 save(target+"-command.json",command); console.log(command);
}else{console.error('Use node lab.js build | evaluate | command drone "fly a square" | command ring "patrol the ring"');process.exitCode=2;}

