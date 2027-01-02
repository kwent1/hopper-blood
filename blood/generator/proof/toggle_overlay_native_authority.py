#!/usr/bin/env python3
"""Actual final common native converter exact state/raw proof and narrow
new Sunrise overlay source-authority controls. No game behavior claim."""
import argparse,hashlib,json,pathlib,subprocess
def proof(binary,preflight):
    src='package demo; import net.fabricmc.api.ClientModInitializer; import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents; import net.minecraft.network.chat.Component; public final class Main implements ClientModInitializer { @Override public void onInitializeClient(){ClientTickEvents.END_CLIENT_TICK.register(client->{if(client.player==null)return;client.gui.hud.setOverlayMessage(Component.literal("test"),false);});}}'
    mut={
      'no-component-import':src.replace('import net.minecraft.network.chat.Component;',''),
      'wrong-component-import':src.replace('net.minecraft.network.chat.Component','fake.Component'),
      'foreigner':src.replace('client.gui.hud','other.gui.hud'),
      'old-gui':src.replace('client.gui.hud','client.gui'),
      'animated':src.replace(',false',',true'),
      'computed-flag':src.replace(',false',',!true'),
      'dynamic-message':src.replace('Component.literal("test")','Component.literal(dynamic())'),
      'start-phase':src.replace('END_CLIENT_TICK','START_CLIENT_TICK'),
      'missing-event-import':src.replace('import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;',''),
      'foreign-event-import':src.replace('net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents','fake.ClientTickEvents'),
      'shadowed-event':src.replace('public void onInitializeClient(){','public void onInitializeClient(){Object ClientTickEvents=null;'),
      'shadowed-component':src.replace('client.gui.hud.setOverlayMessage','Object Component=null;client.gui.hud.setOverlayMessage'),
      'shadowed-client':src.replace('if(client.player==null)return;','if(client.player==null)return;client=other;')
    }
    def converted(path,text):
        return json.loads(subprocess.run([binary],input=json.dumps([{'path':path,'text':text}]),text=True,capture_output=True,check=True).stdout)
    rows=[]
    for name,text in [('valid',src),*mut.items()]:
        r=converted('Main.java',text)
        sun=[l for blocks in r['sunrise'].values() for b in blocks for l in b['lines']]
        raw=[l for blocks in r['hooks'].values() for b in blocks for l in b['lines']]
        adapted=any('host.set_overlay_message(' in l for l in sun)
        assert adapted==(name=='valid')
        rows.append({'case':name,'adapted':adapted,'sunrise':sun,'raw':raw})
    original=[]
    for p in sorted(preflight.glob('*/preflight-receipt.json')):
        old=json.load(open(p));case=old['fixture'];target=old['target'];source=preflight/(case+'-'+target+'-inputs')/'src/main/java/demo/Main.java'
        r=converted('src/main/java/demo/Main.java',source.read_text());ref=old['original_rust']
        assert r['hooks']==ref['hooks'] and r['variables']==ref['variables'] and r['converted']==r['statements']==ref['converted']==ref['statements']==7 and r['kept']==0
        sun=r['sunrise']['client_tick_post'][0]['lines'];assert any('host.set_overlay_message(' in l for l in sun) and not any('TODO' in l for l in sun)
        original.append({'fixture':case,'target':target,'source_text_sha512':old['source_text_sha512'],'raw_hooks_exact':True,'state_declaration_exact':True,'converted':r['converted'],'sunrise_raw_overlay_correction':sun})
    assert len(original)==6
    return {'scope':'Actual release common native converter, original Rust raw hooks/state exact; pinned Sunrise local Hud literal false correction and strict receiver/import/flag authority. Existing generic raw key selector is adapted in project/source generator. No stock or gameplay claim from this proof alone.','sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'authority_cases':rows,'original_raw_cases':original}
def main():
    p=argparse.ArgumentParser();p.add_argument('--converter',type=pathlib.Path,required=True);p.add_argument('--preflight',type=pathlib.Path,required=True);p.add_argument('--report',type=pathlib.Path,required=True);a=p.parse_args();r=proof(a.converter,a.preflight);a.report.write_text(json.dumps(r,indent=2)+'\n');print(len(r['original_raw_cases']),len(r['authority_cases']))
if __name__=='__main__':main()
