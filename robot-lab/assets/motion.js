if(window.gsap && window.ScrollTrigger){
 gsap.registerPlugin(ScrollTrigger);
 const media=gsap.matchMedia();
 media.add("(min-width: 760px) and (prefers-reduced-motion: no-preference)",()=>{
   document.querySelectorAll(".split").forEach(section=>{
     const title=section.querySelector("h2");
     ScrollTrigger.create({trigger:section,start:"top 15%",end:()=>"+="+Math.max(0,section.offsetHeight-title.offsetHeight),pin:title,pinSpacing:false,invalidateOnRefresh:true});
   });
   document.querySelectorAll(".reveal").forEach(p=>{
     const words=p.textContent.trim().split(/\s+/);
     p.textContent="";
     const spans=words.map(word=>{const span=document.createElement("span");span.textContent=word+" ";p.append(span);return span;});
     gsap.fromTo(spans,{opacity:.2},{opacity:1,stagger:.08,scrollTrigger:{trigger:p,start:"top 95%",end:"center 57%",scrub:true}});
   });
   document.fonts.ready.then(()=>ScrollTrigger.refresh());
 });
}
document.querySelectorAll("details").forEach(item=>item.addEventListener("toggle",()=>window.ScrollTrigger?.refresh()));