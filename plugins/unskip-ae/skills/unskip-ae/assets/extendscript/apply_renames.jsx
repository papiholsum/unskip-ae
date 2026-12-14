// Rename imported clips to their select names. TSV rows: seq name, V1 index, start frame, source name, select name.
// Guarded: the V1 clip must still carry the source name; audio is matched by identical start ticks (not by track index:
// Premiere can shift audio track numbers on import, PROJECT-E 2026-12-12).
function unskipSeqs(){var r=app.project.rootItem,u=null;for(var i=0;i<r.children.numItems;i++){var c=r.children[i];if(c.name=='_UNSKIP AE'&&c.type==2)u=c;}
 if(!u)return null;var ids={};(function walk(b){for(var i=0;i<b.children.numItems;i++){var c=b.children[i];if(c.type==2)walk(c);else ids[c.nodeId]=1;}})(u);
 var byId={},byName={};for(var q=0;q<app.project.sequences.numSequences;q++){var s=app.project.sequences[q];if(ids[s.projectItem.nodeId]){byId[s.sequenceID]=s;byName[s.name]=s;}}
 return {byId:byId,byName:byName};}
var U=unskipSeqs();if(!U)return 'no _UNSKIP AE bin';
var f=new File('__TSV__');f.encoding='UTF-8';if(!f.open('r'))return 'cannot open TSV';var L=f.read().split(String.fromCharCode(10));f.close();
var stem=function(n){return String(n).replace(/\.(mp4|mxf|mov|wav)$/i,'');};
var ok=0,bad=[];
for(var i=0;i<L.length;i++){if(!L[i])continue;var p=L[i].split('\t');var s=U.byName[p[0]];if(!s){bad.push('noseq '+p[0]);continue;}
 var v=s.videoTracks[0].clips[parseInt(p[1],10)];if(!v){bad.push('noclip '+p[0]+'#'+p[1]);continue;}
 if(stem(v.name)!=stem(p[3])&&String(v.name)!=p[4]){bad.push('guard '+p[0]+'#'+p[1]+' '+v.name);continue;}
 var st=v.start.ticks;v.name=p[4];
 for(var a=0;a<s.audioTracks.numTracks;a++){var ac=s.audioTracks[a].clips;for(var k=0;k<ac.numItems;k++){var c=ac[k];if(c.start.ticks==st&&stem(c.name)==stem(p[3]))c.name=p[4];}}
 ok++;}
return 'renamed '+ok+' cuts; problems '+bad.length+(bad.length?': '+bad.slice(0,8).join(' | '):'');
