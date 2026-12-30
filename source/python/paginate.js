edition => {
  const root = document.querySelector("main")
  const blocks = Array.from(root.children).filter(node => node.tagName !== "NAV")
  root.replaceChildren()
  let body
  let count = 0
  function page() {
    count++
    const sheet = document.createElement("section")
    sheet.className = "sheet"
    sheet.innerHTML = '<div class="line top"><span>AI TRUST &nbsp; / &nbsp; REPLICATION</span><span>'+edition+' &nbsp; · &nbsp; CODE &amp; RESULTS</span></div><div class="content"></div><div class="line bottom"><span>INFORMATION QUALITY &amp; FOLLOW-UP</span><span class="folio"></span></div>'
    root.append(sheet)
    body = sheet.querySelector(".content")
  }
  page()
  const remaining = () => body.getBoundingClientRect().bottom - (body.lastElementChild || body).getBoundingClientRect().bottom
  const fits = () => remaining() > 1
  for (const block of blocks) {
    if (block.classList.contains("appendix") && body.childElementCount) page()
    if (body.childElementCount && /^H[234]$/.test(block.tagName) && remaining()<155) page()
    body.append(block)
    if(fits()) continue
    block.remove()
    if (block.classList.contains("source")) {
      const lines=block.innerHTML.trimEnd().split("\n")
      if (lines.length>19) {
        if (body.childElementCount && remaining() <= 265) page()
        let cursor=0
        while(cursor<lines.length){
          const part=block.cloneNode(false)
          if(cursor) part.dataset.label += "  /  continued"
          body.append(part)
          let last=cursor
          while(last<lines.length){
            part.innerHTML=lines.slice(cursor,last+1).join("\n")
            if(!fits()) break
            last++
          }
          if(last===cursor) throw Error("Cannot fit a line of code")
          if(last<lines.length && lines.length-last<5) last-=5-(lines.length-last)
          if(last<lines.length) {
            for(let i=last;i>Math.max(cursor+8,last-10);i--){
              if(!lines[i].trim()){last=i;break}
            }
          }
          part.innerHTML=lines.slice(cursor,last).join("\n")
          cursor=last
          if(cursor<lines.length) page()
        }
        continue
      }
    }
    if(body.childElementCount) {
      const move=[]
      while(body.lastElementChild && /^H[234]$/.test(body.lastElementChild.tagName)) {
        move.unshift(body.lastElementChild)
        body.lastElementChild.remove()
      }
      page()
      body.append(...move)
    }
    body.append(block)
    if(!fits()) throw Error("Element too large for A4: "+block.innerText.slice(0,55))
  }
  document.querySelectorAll(".folio").forEach((n,i)=>n.textContent=String(i+1).padStart(2,"0")+"  /  "+count)
  const errors=Array.from(document.querySelectorAll(".content")).filter(x=>x.scrollHeight>x.clientHeight+2 || x.scrollWidth>x.clientWidth+2)
  if(errors.length) throw Error("Overflow on "+errors.length+" pages")
  return count
}
