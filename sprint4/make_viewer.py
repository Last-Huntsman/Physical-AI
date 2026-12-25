"""Build offline episode comparators with relative MP4 paths (standard library)."""
import csv
import json
from pathlib import Path

TEMPLATE = """<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Panda · Парное сравнение</title>
<style>
*{box-sizing:border-box}body{max-width:1060px;margin:0 auto;padding:32px 22px;background:#f4f6f7;color:#10273a;font:16px/1.5 system-ui}
header,.controls{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
small{font-weight:680;letter-spacing:.11em;font-size:12px;color:#007865}h1{font-size:clamp(23px,4vw,36px);line-height:1.2;margin:.4em 0}
p{margin:.5em 0;color:#455669}a{color:#006354}main{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:16px 0}
section{padding:14px;background:white;border-radius:16px;border:1px solid #d6e0e5}select,button{font:inherit;font-weight:600;cursor:pointer;border:1px solid #ccd9dc;background:white;color:#163545;border-radius:8px;padding:8px}
select{max-width:100%;width:100%}button.active,#go{background:#12354c;color:white}button{min-width:36px}
video{display:block;width:100%;max-height:374px;background:#102336;object-fit:contain;margin:12px 0;border-radius:8px}
output{display:block;font-variant-numeric:tabular-nums}strong{font-weight:700;color:#00745b}strong.miss{color:#a3480f}
#picks{display:flex;gap:5px;flex-wrap:wrap;margin:15px 0}#picks button{font-size:14px;padding:6px;border-bottom:4px solid #c8d6dd}
#picks button.diff{border-bottom-color:#da7b29}input{width:100%;accent-color:#007b66;margin:16px 0}
@media(max-width:650px){body{padding:14px}main{gap:6px}section{padding:6px}select,output{font-size:13px}}
</style>
<header><small>FRANKA PANDA  /  __SPRINT__</small><a href="RESULTS.md">Отчёт</a></header>
<h1>__TITLE__</h1>
<p>Выберите две серии и номер старта. Оранжевой чертой выделены старты с разными исходами.</p>
<div id="picks"></div><div class="controls"><b id="info"></b><span id="pairs"></span></div>
<main><section><select aria-label="Левая серия"></select><video muted playsinline preload="auto"></video><output></output></section>
<section><select aria-label="Правая серия"></select><video muted playsinline preload="auto"></video><output></output></section></main>
<div class="controls"><button id="go">▶ Воспроизвести пару</button><button id="again">К началу</button><span id="clock"></span><a id="raw0">MP4 слева</a><a id="raw1">MP4 справа</a></div>
<input aria-label="Модельное время" type="range" min="0" max="1" value="0" step="0.01">
<p>Короткий эпизод остаётся на последнем кадре. Ползунок показывает время симуляции. __NOTE__</p>
<p id="error" role="status"></p><p><a href="../README.md">Происхождение данных</a></p>
<script>
const data=__DATA__,labels=__LABELS__,folder="__DIR__/";
const $=s=>document.querySelector(s),many=s=>[...document.querySelectorAll(s)];
const vids=many("video"),sels=many("select"),outputs=many("output"),slider=$("input"),btn=$("#go");
let index=__INDEX__, spans=[],playing=false,anim=0,t0=0,base=0;
function stop(){playing=false;cancelAnimationFrame(anim);vids.forEach(v=>v.pause());btn.textContent="▶ Воспроизвести пару";}
function seek(t){
 slider.value=t;
 vids.forEach((v,k)=>{if(v.readyState>=1)v.currentTime=spans[k].start+Math.min(t,spans[k].length);});
 clockText(t);
}
function clockText(t){$("#clock").textContent=t.toFixed(2)+" / "+Number(slider.max).toFixed(2)+" с";}
function update(){
 stop();const [a,b]=sels.map(s=>s.value);
 spans=[data[a][index],data[b][index]];slider.max=Math.max(...spans.map(s=>s.length));
 $("#picks").replaceChildren();let differences=0;
 data[a].forEach((row,i)=>{
  const el=document.createElement("button"),diff=row.hit!==data[b][i].hit;
  if(diff)differences++;
  el.textContent=i+1;el.classList.toggle("diff",diff);el.classList.toggle("active",i===index);
  el.onclick=()=>{index=i;update()};$("#picks").append(el);
 });
 $("#info").textContent="Старт "+(index+1)+"  ·  seed "+spans[0].seed;
 $("#pairs").textContent="Разные исходы на "+differences+" из "+data[a].length+" стартов";
 vids.forEach((v,k)=>{
  const file=folder+sels[k].value+".mp4",r=spans[k];
  $("#raw"+k).href=file;
  if(v.getAttribute("src")!==file){v.src=file;v.load();}
  outputs[k].innerHTML='<strong class="'+(r.hit?'':'miss')+'">'+(r.hit?'Доставка':'Без доставки')+'</strong> · '+r.mm.toFixed(1)+' мм · '+r.steps+' шагов';
 });
 seek(0);
}
function tick(now){
 if(!playing)return;
 const t=Math.min(Number(slider.max),base+(now-t0)/1000);
 slider.value=t;clockText(t);
 vids.forEach((v,k)=>{
   const s=spans[k];
   if(t>=s.length){if(!v.paused)v.pause();if(Math.abs(v.currentTime-s.start-s.length)>.001)v.currentTime=s.start+s.length;}
   else if(v.readyState>=2&&Math.abs(v.currentTime-s.start-t)>.12)v.currentTime=s.start+t;
 });
 if(t>=Number(slider.max)){stop();return;}
 anim=requestAnimationFrame(tick);
}
sels.forEach((s,k)=>{
 for(const [id,title] of Object.entries(labels))s.add(new Option(title,id));
 s.selectedIndex=k;s.onchange=update;
 const v=vids[k];v.onloadedmetadata=()=>{v.currentTime=spans[k].start+Math.min(+slider.value,spans[k].length)};
 v.onerror=()=>{$("#error").textContent="Распакуйте ZIP целиком и откройте страницу в браузере с поддержкой MP4."};
});
btn.onclick=async()=>{
 if(playing){stop();return;}
 if(+slider.value>=+slider.max-.005)seek(0);
 base=+slider.value;seek(base);
 try{
 playing=true;btn.textContent="Пауза";
 await Promise.all(vids.map((v,k)=>base<spans[k].length?v.play():Promise.resolve()));
 if(!playing)return;t0=performance.now();anim=requestAnimationFrame(tick);
 }catch(e){if(playing){stop();$("#error").textContent="Не удалось начать просмотр. Откройте MP4 по ссылке.";}}
};
slider.oninput=()=>{stop();seek(+slider.value)};
$("#again").onclick=()=>{stop();seek(0)};
update();
</script></html>"""


def render(name, folder, titles, title, note, index):
    home = Path(__file__).resolve().parents[1] / name
    data = {}
    seeds = None
    for model in titles:
        with (home/folder/(model+".csv")).open() as stream:
            observations = list(csv.DictReader(stream))
        sequence = [r["seed"] for r in observations]
        if seeds is not None:
            assert seeds == sequence
        seeds = sequence
        offset = 0
        data[model] = []
        for row in observations:
            steps = int(row["steps"])
            frames, fps = ((int(row["frames"]),20) if "frames" in row else ((steps+4)//5+1,10))
            data[model].append(dict(start=offset/fps, length=(frames-1)/fps, steps=steps,
                                    hit=int(row["success"]), mm=1000*float(row["end_distance_m"]),
                                    seed=int(row["seed"])))
            offset += frames
    html = TEMPLATE
    for key,value in dict(DIR=folder, LABELS=json.dumps(titles,ensure_ascii=False), DATA=json.dumps(data),
                          TITLE=title,NOTE=note,SPRINT=name.upper(),INDEX=str(index)).items():
        html = html.replace("__"+key+"__",value)
    (home / "compare.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    render("sprint4","measurements",{"best":"10k · эпоха 97","last":"10k · эпоха 100",
           "small":"1k · эпоха 95","expert":"RL-эксперт"},"Пять секунд на перенос",
           "Показаны наблюдения камеры гриппера до действия и после каждого шага.",1)
    render("sprint3","results",{"baseline":"Baseline","baseline_noise":"Baseline + шум",
           "max_iters_500":"500 итераций","max_iters_500_noise":"500 итераций + шум",
           "box_target_strong":"box_target = 40","qpos_strong":"robot_target_qpos = 30",
           "box_target_zero":"box_target = 0"},"Устойчивость захвата и доставки",
           "Вид со стороны восстановлен из состояний MuJoCo с интервалом пять шагов.",0)
