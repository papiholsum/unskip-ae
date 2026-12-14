// Queue whole sequences in Adobe Media Encoder. DON'T use the connector's add_to_render_queue to "only queue": it always calls
// startBatch() (it ignores startImmediately:false). __START__ = false queues only; true also starts the queue.
// Output name = sequence name. Refuses to overwrite an existing file (ask the editor first).
var SEQS=__SEQ_IDS__;var EPR='__EPR__';var OUT='__OUT_DIR__/';var START=__START__;
var D=new Folder(OUT);if(!D.exists)D.create();if(!new File(EPR).exists)return 'no preset '+EPR;
app.encoder.launchEncoder();var r=[];
for(var z=0;z<SEQS.length;z++){var s=null;for(var i=0;i<app.project.sequences.numSequences;i++)if(app.project.sequences[i].sequenceID==SEQS[z])s=app.project.sequences[i];
 if(!s){r.push('missing '+SEQS[z]);continue;}var out=OUT+s.name+'.mp4';if(new File(out).exists){r.push('EXISTS, skipped: '+out);continue;}
 var job=app.encoder.encodeSequence(s,out,EPR,app.encoder.ENCODE_ENTIRE,0);r.push(s.name+' -> '+out+' job '+job);}
if(START)app.encoder.startBatch();
return r.join('\n')+(START?'\nqueue started':'\nqueued, NOT started');
