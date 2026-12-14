// Rec.709 pass (references/rec709-pass.md): one Lumetri Color per V1 clip with ONLY the Input LUT set, chosen per clip by a
// media-path rule. __RULES__ = [['/FX3/', '/abs/Slog3-S-Gamut3.Cine_To_s709_V200.cube'], ['', '/abs/CinemaGamut_CanonLog2-to-Canon709_65_Ver.1.0.cube']]
// (first rule whose substring is in the media path wins; '' = default). Skips clips that already have that LUT; stops on a
// clip that has a different Lumetri (report it, don't overwrite). ~15-75 ms per clip; keep a call under ~1000 clips.
var SEQS=__SEQ_IDS__;var RULES=__RULES__;
function lum(c){for(var i=c.components.numItems-1;i>=0;i--)if(String(c.components[i].displayName)=='Lumetri Color')return c.components[i];return null;}
function bc(comp){for(var i=0;i<comp.properties.numItems;i++)if(String(comp.properties[i].displayName)=='Basic Correction')return i;return -1;}
function setLut(comp,f){var b=bc(comp);if(b<0||String(comp.properties[b+4].displayName)!='Input LUT')return 'layout';comp.properties[b+1].setValue(1,true);comp.properties[b+2].setValue(f+'/',true);comp.properties[b+4].setValue(1,true);var pa=String(comp.properties[b+2].getValue()).replace(/\/+$/,'');var ix=comp.properties[b+4].getValue();if(pa!=f)return 'path:'+pa;if(ix!=1)return 'idx:'+ix;return 'ok';}
function lutOf(c){var b=bc(c);return [String(c.properties[b+2].getValue()).replace(/\/+$/,''),c.properties[b+4].getValue()];}
function pick(path){for(var i=0;i<RULES.length;i++)if(RULES[i][0]==''||path.indexOf(RULES[i][0])>=0)return RULES[i][1];return null;}
app.enableQE();var seqs=app.project.sequences;var eff=qe.project.getVideoEffectByName('Lumetri Color');var all=[];
for(var z=0;z<SEQS.length;z++){var SEQ=SEQS[z];var s=null;for(var i=0;i<seqs.numSequences;i++)if(seqs[i].sequenceID==SEQ)s=seqs[i];if(!s){all.push('missing '+SEQ);continue;}
 if(!app.project.activeSequence||app.project.activeSequence.sequenceID!=SEQ){app.project.openSequence(SEQ);app.project.activeSequence=s;$.sleep(400);}
 var qs=qe.project.getActiveSequence();if(qs.name!=s.name){all.push('QE mismatch '+s.name+'/'+qs.name);break;}
 var qt=qs.getVideoTrackAt(0);var map={};for(var q=0;q<qt.numItems;q++){var it=qt.getItemAt(q);if(String(it.type)=='Clip')map[String(it.start.ticks)]=it;}
 var res=[],nOk=0,nSkip=0;var n=s.videoTracks[0].clips.numItems;
 for(var j=0;j<n;j++){var c=s.videoTracks[0].clips[j];var f=pick(c.projectItem.getMediaPath());if(!f){res.push(j+' no rule');break;}
  var ex=lum(c);if(ex){var l=lutOf(ex);if(l[0]==f&&l[1]==1){nSkip++;continue;}res.push(j+' has other lumetri '+l[0]);break;}
  var qc=map[String(c.start.ticks)];if(!qc){res.push(j+' no qe');break;}qc.addVideoEffect(eff);c=s.videoTracks[0].clips[j];var cp=lum(c);if(!cp){res.push(j+' add failed');break;}
  var r=setLut(cp,f);if(r!='ok'){res.push(j+' '+r);break;}nOk++;}
 all.push(s.name+': '+n+' clips, '+nOk+' set, '+nSkip+' already, errors '+res.join('|'));if(res.length)break;}
return all.join('\n');
