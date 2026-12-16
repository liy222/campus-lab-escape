// Offline format conversion only. The runtime never needs sharp.
// Pass an original frontend/public tree and a separate, empty destination.
const fs = require('node:fs/promises');
const path = require('node:path');
const {createHash} = require('node:crypto');
const sharp = require('sharp');
sharp.concurrency(1);
const sha256 = data => createHash('sha256').update(data).digest('hex');

async function compare(original, encoded) {
  const image = await sharp(encoded).ensureAlpha().raw().toBuffer({resolveWithObject:true});
  const {width, height, channels} = image.info;
  if (width !== original.info.width || height !== original.info.height || channels !== 4)
    throw new Error('Image geometry changed');
  let squared = 0, visible = 0;
  for (let i=0; i<image.data.length; i+=4) {
    const a = original.data[i+3];
    if (image.data[i+3] !== a) throw new Error('Transparency changed');
    if (!a) continue;
    for (let c=0; c<3; c++) squared += ((image.data[i+c]-original.data[i+c])*a/255)**2;
    visible++;
  }
  if (!visible) throw new Error('Empty artwork');
  return squared === 0 ? 100 : 10*Math.log10(255*255*3*visible/squared);
}

async function encode(source, target, name) {
  const original = await fs.readFile(path.join(source, name));
  const pixels = await sharp(original).ensureAlpha().raw().toBuffer({resolveWithObject:true});
  let encoded, quality, psnr;
  for (quality of [90, 96, 'lossless']) {
    encoded = await sharp(original).webp(quality === 'lossless' ?
      {lossless:true, effort:5} : {quality, effort:5, alphaQuality:100, smartSubsample:true}).toBuffer();
    psnr = await compare(pixels, encoded);
    if (psnr >= 35) break;
  }
  if (!(psnr >= 35)) throw new Error('Visible-pixel quality failed: ' + name);
  const file = path.join(target, name.replace(/\.png$/i, '.webp'));
  await fs.mkdir(path.dirname(file), {recursive:true});
  await fs.writeFile(file, encoded, {flag:'wx'});
  return {name:name.split(path.sep).join('/'), quality, width:pixels.info.width, height:pixels.info.height,
    original_sha256:sha256(original), webp_sha256:sha256(encoded),
    source_bytes:original.length, bytes:encoded.length, psnr_db:+psnr.toFixed(3)};
}

async function main([input, output]) {
  if (!input || !output) throw new Error('node scripts/encode_web_art.cjs <source> <new-output>');
  const source=path.resolve(input), target=path.resolve(output);
  const names=(await fs.readdir(source,{recursive:true})).filter(n=>/\.png$/i.test(n)).sort();
  if(!names.length || target.startsWith(source+path.sep)) throw new Error('Expected a separate output and PNG sources');
  await fs.mkdir(target);
  const rows=[];
  for(let i=0; i<names.length; i+=3){
    const batch=await Promise.all(names.slice(i,i+3).map(name=>encode(source,target,name)));
    rows.push(...batch);
  }
  await fs.writeFile(path.join(target,'conversion.json'), JSON.stringify({
    sharp:sharp.versions.sharp, libwebp:sharp.versions.webp, alpha:'exact', files:rows
  },null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify({count:rows.length, original:rows.reduce((n,f)=>n+f.source_bytes,0),
    webp:rows.reduce((n,f)=>n+f.bytes,0), minimum_psnr_db:Math.min(...rows.map(r=>r.psnr_db)),
    lossless:rows.filter(f=>f.quality==='lossless').length}));
}
main(process.argv.slice(2)).catch(error=>{ console.error(error); process.exitCode=1; });
