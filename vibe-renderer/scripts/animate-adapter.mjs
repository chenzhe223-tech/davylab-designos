import {mkdir,mkdtemp,cp,lstat,readFile,writeFile,copyFile,rm,realpath} from 'node:fs/promises';
import {dirname,join,resolve,relative,isAbsolute,sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {createReadStream} from 'node:fs';
import {runRendererCommand} from './process-runner.mjs';
import {inspectMp4} from './qa-video.mjs';

const generated = /^(?:index\.html|frames(?:-.*)?|renders|review(?:-.*)?)$/;
const inside = (root,path) => {const r=relative(root,path);return r===''||(!isAbsolute(r)&&r!=='..'&&!r.startsWith('..'+sep));};

// Local operator only. Both the installed Skill and authored piece execute trusted code.
// Never expose this CLI directly to untrusted browser/API requests.
export async function renderAnimatePiece({skillRoot,pieceDir,outputDir,expectedSeconds}){
 if(!Number.isInteger(expectedSeconds)||expectedSeconds<15||expectedSeconds>120)throw new Error('Expected duration must be 15–120 whole seconds');
 const skill=await realpath(skillRoot),piece=await realpath(pieceDir),out=resolve(outputDir);
 const parent=await realpath(dirname(out));
 const destination=join(parent,relative(dirname(out),out));
 if(inside(piece,destination)||inside(skill,destination))throw new Error('Output must be outside the source piece and Skill');
 const build=join(skill,'tools','build.mjs'),exporter=join(skill,'tools','export.mjs');
 for(const script of [build,exporter])if(!(await lstat(script)).isFile())throw new Error('Invalid Animate tool');
 const metadata=JSON.parse(await readFile(join(piece,'piece.json'),'utf8'));
 if(metadata.format?.duration!=null&&Math.abs(metadata.format.duration-expectedSeconds)>.01)throw new Error('Piece duration differs from requested duration');
 const stage=await mkdtemp(join(dirname(piece),'.vibe-animate-'));
 let created=false;
 try{
  await cp(piece,stage,{recursive:true,filter:async source=>{
   const rel=relative(piece,source);if(rel&&generated.test(rel.split(sep)[0]))return false;
   const info=await lstat(source);if(!info.isFile()&&!info.isDirectory())throw new Error('Unsupported source entry: '+rel);return true;
  }});
  await runRendererCommand(process.execPath,[build,stage],{cwd:stage});
  await runRendererCommand(process.execPath,[exporter,stage,'--workers','2'],{cwd:stage,timeoutMs:900000});
  const video=join(stage,'renders','final.mp4');
  const qa=await inspectMp4(video,{expectedSeconds});
  if((metadata.format?.width!=null&&qa.width!==metadata.format.width)||(metadata.format?.height!=null&&qa.height!==metadata.format.height))throw new Error('Video dimensions differ from piece metadata');
  const hash=createHash('sha256');for await(const chunk of createReadStream(video))hash.update(chunk);
  const sha256=hash.digest('hex');
  await mkdir(destination);created=true;
  await copyFile(video,join(destination,'final.mp4'));
  const receipt={engine:'animate',status:'media-qa-passed',artisticReview:'pending',sha256,qa};
  await writeFile(join(destination,'receipt.json'),JSON.stringify(receipt,null,2)+'\n',{flag:'wx'});
  return receipt;
 }catch(error){if(created)await rm(destination,{recursive:true,force:true});throw error;}
 finally{await rm(stage,{recursive:true,force:true});}
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const [skillRoot,pieceDir,outputDir,seconds]=process.argv.slice(2);
 if(!skillRoot||!pieceDir||!outputDir||!seconds){console.error('Usage: node animate-adapter.mjs <skill root> <trusted piece> <new output dir> <seconds>');process.exitCode=2;}
 else renderAnimatePiece({skillRoot,pieceDir,outputDir,expectedSeconds:Number(seconds)}).then(r=>console.log(JSON.stringify(r,null,2)),e=>{console.error('Animate failed: '+e.message);process.exitCode=1;});
}
