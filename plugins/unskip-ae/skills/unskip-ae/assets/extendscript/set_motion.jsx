// Motion per V1 clip from <name>.motion.tsv (seq name, V1 index, clip stem, rotation, scale). Guarded by the clip's source
// name; every value is read back. One sequence per call keeps it under the bridge timeout (692 clips ran fine).
function unskipSeqs(){var r=app.project.rootItem,u=null;for(var i=0;i<r.children.numItems;i++){var c=r.children[i];if(c.name=='_UNSKIP AE'&&c.type==2)u=c;}
 if(!u)return null;var ids={};(function walk(b){for(var i=0;i<b.children.numItems;i++){var c=b.children[i];if(c.type==2)walk(c);else ids[c.nodeId]=1;}})(u);
 var byId={},byName={};for(var q=0;q<app.project.sequences.numSequences;q++){var s=app.project.sequences[q];if(ids[s.projectItem.nodeId]){byId[s.sequenceID]=s;byName[s.name]=s;}}
 return {byId:byId,byName:byName};}
var U=unskipSeqs();if(!U)return 'no _UNSKIP AE bin';
var f=new File('__TSV__');if(!f.open('r'))return 'cannot open TSV';var L=f.read().split(String.fromCharCode(10));f.close();
var out=[],P={};for(var i=0;i<L.length;i++){if(!L[i])continue;var p=L[i].split('\t');(P[p[0]]=P[p[0]]||[]).push(p);}
for(var n in P){var s=U.byName[n];if(!s){out.push(n+': not in _UNSKIP AE');continue;}var v=s.videoTracks[0].clips,ok=0,bad=[];
 for(var j=0;j<P[n].length;j++){var R=P[n][j];var c=v[parseInt(R[1],10)];var nm=c&&c.projectItem?String(c.projectItem.name).replace(/\.(mp4|mxf|mov)$/i,''):'';
  if(!c||nm!=R[2]){bad.push(R[1]+':'+nm);continue;}var m=null;for(var k=0;k<c.components.numItems;k++)if(c.components[k].displayName=='Motion')m=c.components[k];
  if(!m){bad.push(R[1]+':nomotion');continue;}var sc=null,ro=null;for(var k=0;k<m.properties.numItems;k++){var pr=m.properties[k];if(pr.displayName=='Scale')sc=pr;if(pr.displayName=='Rotation')ro=pr;}
  sc.setValue(parseFloat(R[4]),true);ro.setValue(parseFloat(R[3]),true);
  if(Math.abs(sc.getValue()-parseFloat(R[4]))>1e-3||Math.abs(ro.getValue()-parseFloat(R[3]))>1e-3)bad.push(R[1]+':readback');else ok++;}
 out.push(n+': '+ok+' set, '+bad.length+' bad '+bad.slice(0,5).join(','));}
return out.join(' ; ');
