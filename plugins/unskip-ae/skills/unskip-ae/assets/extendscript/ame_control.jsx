// Stop or clear Media Encoder's queue from Premiere through BridgeTalk. __AME_TARGET__ e.g. 'ame-26.0' (BridgeTalk.getSpecifier('ame')).
// __ACTION__: 'stop' (stopBatch) | 'clear' (removeAllBatchItems) | 'status'. AME writes its answer to a file (BridgeTalk replies
// don't come back through the connector). Never use addDLToBatch on a big project: AME imported every media file for 17+ min.
var ACT='__ACTION__';var OUTF=Folder.temp.fsName+'/ame_control.txt';var bt=new BridgeTalk();bt.target='__AME_TARGET__';
var body={stop:"app.getEncoderHost().stopBatch();",clear:"app.getExporter().removeAllBatchItems();",status:""}[ACT];
bt.body="var h=app.getEncoderHost();"+body+"var f=new File('"+OUTF+"');f.open('w');f.write('running='+h.isBatchRunning());f.close();";
bt.send(10);$.sleep(1500);var f=new File(OUTF);if(!f.exists)return 'no answer yet: read '+OUTF;f.open('r');var t=f.read();f.close();return ACT+': '+t;
