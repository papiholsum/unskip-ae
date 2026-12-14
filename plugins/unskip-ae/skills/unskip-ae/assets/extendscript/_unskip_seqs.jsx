// shared snippet (paste at the top of a template): sequences that live inside _UNSKIP AE, by sequenceID and by name
function unskipSeqs(){var r=app.project.rootItem,u=null;for(var i=0;i<r.children.numItems;i++){var c=r.children[i];if(c.name=='_UNSKIP AE'&&c.type==2)u=c;}
 if(!u)return null;var ids={};(function walk(b){for(var i=0;i<b.children.numItems;i++){var c=b.children[i];if(c.type==2)walk(c);else ids[c.nodeId]=1;}})(u);
 var byId={},byName={};for(var q=0;q<app.project.sequences.numSequences;q++){var s=app.project.sequences[q];if(ids[s.projectItem.nodeId]){byId[s.sequenceID]=s;byName[s.name]=s;}}
 return {byId:byId,byName:byName};}
