"""generates the thin per-program entry files for each dimension"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import os
R=ROOT+'/shaders/'
P={n:('gbuffers',d) for n,d in {'gbuffers_terrain':['GB_TERRAIN'],'gbuffers_terrain_solid':['GB_TERRAIN','GB_SOLID'],'gbuffers_block':['GB_BLOCK'],'gbuffers_entities':['GB_ENTITY'],'gbuffers_entities_glowing':['GB_ENTITY'],'gbuffers_item':['GB_ENTITY'],'gbuffers_hand':['GB_HAND']}.items()}
P.update({n:('forward',d) for n,d in {'gbuffers_water':['FW_WATER'],'gbuffers_textured':['FW_PARTICLE'],'gbuffers_textured_lit':['FW_PARTICLE'],'gbuffers_basic':['FW_NOTEX'],'gbuffers_weather':['FW_RAIN'],'gbuffers_beaconbeam':['FW_EMISSIVE 4.0'],'gbuffers_spidereyes':['FW_EMISSIVE 3.0'],'gbuffers_armor_glint':['FW_EMISSIVE 0.55','FW_GLINT'],'gbuffers_lightning':['FW_NOTEX','FW_EMISSIVE 30.0'],'gbuffers_damagedblock':['FW_CRACK'],'gbuffers_hand_water':['FW_WATER','GB_HAND'],'gbuffers_entities_translucent':['FW_ENTITY'],'gbuffers_block_translucent':['FW_ENTITY'],'gbuffers_particles_translucent':['FW_PARTICLE']}.items()})
P['shadow_solid']=('shadow',['SHADOW_SOLID'])
for n in ('gbuffers_skybasic','gbuffers_skytextured','gbuffers_clouds'): P[n]=('discard',[])
for n in ('shadow','prepare','deferred','deferred1','deferred2','composite','composite1','composite2','composite3','composite4','composite5','final'): P[n]=(n,[])
for dim,df in (('',None),('world-1','WORLD_NETHER'),('world1','WORLD_END')):
    os.makedirs(R+dim,exist_ok=True)
    for f in os.listdir(R+dim):
        if f.endswith(('.vsh','.fsh')): os.remove(os.path.join(R,dim,f))
    for n,(src,defs) in P.items():
        if df and n in('shadow','shadow_solid','deferred1'): continue
        for s in ('VSH','FSH'):
            open(os.path.join(R,dim,n+'.'+s.lower()),'w').write('#version 330 compatibility\n#define '+s+'\n'+(f'#define {df}\n' if df else '')+''.join(f'#define {d}\n' for d in defs)+f'#include "/program/{src}.glsl"\n')
print(len(P))
