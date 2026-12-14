// Export full-size PNGs of one sequence at given timeline frames (QE). TSV rows: frame number, file stem.
// exportFramePNG appends ".png" itself. ~1.2-2.2 s per frame and Premiere is blocked meanwhile: <= 16-25 frames per call;
// past 45 s the bridge times out but Premiere keeps writing, so poll __DIR__ for the files.
app.enableQE();var SEQ='__SEQ_ID__';var s=null;for(var i=0;i<app.project.sequences.numSequences;i++)if(app.project.sequences[i].sequenceID==SEQ)s=app.project.sequences[i];
if(!s)return 'no sequence';app.project.openSequence(SEQ);app.project.activeSequence=s;$.sleep(300);
var d='__DIR__/';var F=new Folder(d);if(!F.exists)F.create();var qs=qe.project.getActiveSequence();if(qs.name!=s.name)return 'QE mismatch';
var f=new File('__TSV__');if(!f.open('r'))return 'cannot open TSV';var L=f.read().split(String.fromCharCode(10));f.close();var tpf=Number(s.timebase);var n=0;
for(var i=0;i<L.length;i++){if(!L[i])continue;var p=L[i].split('\t');var t=Number(p[0])*tpf;s.setPlayerPosition(String(t));if(new File(d+p[1]+'.png').exists)continue;qs.exportFramePNG(qs.CTI.timecode,d+p[1]);n++;}
return 'requested '+n+' frames in '+d;
