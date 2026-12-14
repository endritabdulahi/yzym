// Frozen stories260K encoder. Weight layout follows Karpathy's llama2.c v0.
(function (root) {
"use strict";
function unit(v) {
  const n = Math.hypot(...v) || 1;
  return v.map(x => x / n);
}
function dot(a,b) { return a.reduce((sum,x,i) => sum + x*b[i],0); }
function linear(weights, x, rows) {
  const out = new Float32Array(rows);
  for (let r=0; r<rows; r++) {
    let sum=0, offset=r*x.length;
    for (let c=0; c<x.length; c++) sum += weights[offset+c]*x[c];
    out[r]=sum;
  }
  return out;
}
function norm(x,weights) {
  const scale = 1 / Math.sqrt(dot(x,x)/x.length+1e-5);
  return x.map((v,i)=>v*scale*weights[i]);
}
function rotate(v,position) {
  for (let i=0; i<v.length; i+=2) {
    const theta=position / Math.pow(10000,(i%8)/8);
    const c=Math.cos(theta), s=Math.sin(theta), a=v[i], b=v[i+1];
    v[i]=a*c-b*s; v[i+1]=a*s+b*c;
  }
}
class Encoder {
  constructor(bin,tok) {
    const header=new Int32Array(bin,0,7);
    if (header.join()!=="64,172,5,8,4,512,512" || bin.byteLength!==1056540) throw Error("Unexpected checkpoint");
    const data=new Float32Array(bin,28);
    let cursor=0;
    const take=n=>{const w=data.subarray(cursor,cursor+n); cursor+=n; return w;};
    this.embedding=take(512*64);
    this.layers=Array.from({length:5},()=>({}));
    for (const [key,n] of Object.entries({att:64,q:4096,k:2048,v:2048,o:4096,ff:64,w1:172*64,w2:64*172,w3:172*64}))
      for (const layer of this.layers) layer[key]=take(n);
    this.final=take(64);
    this.vocab=new Map(); this.words=[]; this.scores=[];
    const view=new DataView(tok), decoder=new TextDecoder();
    let offset=4;
    for(let i=0;i<512;i++) {
      const score=view.getFloat32(offset,true), size=view.getInt32(offset+4,true);
      const word=decoder.decode(new Uint8Array(tok,offset+8,size));
      this.words.push(word); this.scores.push(score); this.vocab.set(word,i);
      offset+=8+size;
    }
  }
  tokens(text) {
    let ids=[1,...Array.from(" "+text,c=>this.vocab.get(c) ?? (c.charCodeAt(0)+3))];
    while(true) {
      let best=-Infinity, at=-1, token;
      for(let i=1;i+1<ids.length;i++) {
        const id=this.vocab.get(this.words[ids[i]]+this.words[ids[i+1]]);
        if(id!==undefined && this.scores[id]>best) {best=this.scores[id]; at=i; token=id;}
      }
      if(at<0) return ids;
      ids.splice(at,2,token);
    }
  }
  encode(text) {
    const cache=this.layers.map(()=>({keys:[],values:[]}));
    const pooled=new Float32Array(64);
    for(const [pos,id] of this.tokens(text).entries()) {
      let x=this.embedding.slice(id*64,(id+1)*64);
      for(const [index,l] of this.layers.entries()) {
        const h=norm(x,l.att), q=linear(l.q,h,64), k=linear(l.k,h,32), v=linear(l.v,h,32);
        rotate(q,pos); rotate(k,pos);
        const {keys,values}=cache[index]; keys.push(k); values.push(v);
        const attended=new Float32Array(64);
        for(let head=0;head<8;head++) {
          const start=Math.floor(head/2)*8, query=q.subarray(head*8,head*8+8);
          const scores=keys.map(key=>dot(query,key.subarray(start,start+8))/Math.sqrt(8));
          const peak=Math.max(...scores), probs=scores.map(s=>Math.exp(s-peak));
          const total=probs.reduce((a,b)=>a+b,0);
          for(let t=0;t<=pos;t++) for(let j=0;j<8;j++) attended[head*8+j]+=probs[t]/total*values[t][start+j];
        }
        const attention=linear(l.o,attended,64);
        x=x.map((a,j)=>a+attention[j]);
        const z=norm(x,l.ff), gate=linear(l.w1,z,172), up=linear(l.w3,z,172);
        const delta=linear(l.w2,gate.map((a,j)=>a/(1+Math.exp(-a))*up[j]),64);
        x=x.map((a,j)=>a+delta[j]);
      }
      if(pos>0) norm(x,this.final).forEach((a,j)=>pooled[j]+=a);
    }
    return unit(pooled);
  }
}
const api={Encoder,unit,dot};
if(typeof module!=="undefined") module.exports=api; else root.Tiny=api;
})(globalThis);
