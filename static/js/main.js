document.addEventListener("DOMContentLoaded",()=>{
 document.querySelectorAll(".flash-close").forEach(b=>b.addEventListener("click",()=>b.closest(".flash")?.remove()));
 document.querySelectorAll(".flash").forEach((f,i)=>{setTimeout(()=>f.classList.add("flash-hide"),5000+i*200);setTimeout(()=>f.remove(),5600+i*200);});
});
