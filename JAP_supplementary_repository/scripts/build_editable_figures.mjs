import fs from 'node:fs/promises';
import path from 'node:path';
import { Presentation, PresentationFile } from '@oai/artifact-tool';

const scriptPath = decodeURIComponent(new URL(import.meta.url).pathname).replace(/^\/([A-Za-z]:)/, '$1');
const root = path.resolve(path.dirname(scriptPath), '..');
const figureDir = path.join(root, 'figures', 'publication');
const scenes = JSON.parse(await fs.readFile(path.join(figureDir, 'assembly.json'), 'utf8'));
const presentation = Presentation.create({ slideSize: { width: 1080, height: 780 } });

async function bytes(file) {
  const value = await fs.readFile(file);
  return value.buffer.slice(value.byteOffset, value.byteOffset + value.byteLength);
}
function text(slide,value,position,size=18,bold=false,color='#111111') {
  const box=slide.shapes.add({geometry:'textbox',position,fill:'none',line:{style:'solid',fill:'none',width:0}});
  box.text=value; box.text.style={fontSize:size,bold,color,fontFamily:'Arial'}; return box;
}
for (const scene of scenes) {
  const slide=presentation.slides.add(); slide.background.fill='#FFFFFF';
  const sx=1080/scene.width, sy=720/scene.height;
  for (const component of scene.components) {
    const [x,y,w,h]=component.rect;
    await slide.images.add({blob:await bytes(path.join(figureDir,'components',component.name+'.png')),contentType:'image/png',alt:`${scene.name}: ${component.name}; replaceable component with PNG, SVG and PDF source`,fit:'contain',position:{left:x*scene.width*sx,top:(1-y-h)*scene.height*sy,width:w*scene.width*sx,height:h*scene.height*sy}});
  }
  for (const [label,x,y] of scene.labels) text(slide,label,{left:x*1080,top:(1-y)*720,width:34,height:28},22,true);
  text(slide,scene.name.replace('_',' ').toUpperCase(),{left:20,top:738,width:330,height:24},13,true,'#444444');
  text(slide,'Panels are movable and replaceable; vector/PDF sources and plot data accompany this deck.',{left:360,top:738,width:700,height:24},12,false,'#666666');
  slide.speakerNotes.textFrame.setText(`[Sources]\n${scene.name}: analysis/publication_figures.py; figures/publication/plot_data; figures/publication/components. Experimental panels require restricted source data documented in docs/DATA_AVAILABILITY.md.`);
}
const out=path.join(figureDir,'publication_figures_editable.pptx');
await (await PresentationFile.exportPptx(presentation)).save(out);
for (let i=0;i<presentation.slides.items.length;i++) {
  const blob=await presentation.export({slide:presentation.slides.items[i],format:'png',scale:1});
  await fs.writeFile(path.join(figureDir,`editable-slide-${i+1}.png`),new Uint8Array(await blob.arrayBuffer()));
}
console.log(out);
