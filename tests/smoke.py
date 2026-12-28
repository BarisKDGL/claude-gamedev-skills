from pathlib import Path
import sys, bpy
scripts=Path(__file__).resolve().parents[1]/'skills'/'blueprint-lowpoly-car'/'scripts'
sys.path.insert(0,str(scripts))
sys.dont_write_bytecode=True
for f in scripts.glob('*.py'):
    compile(f.read_bytes(), str(f), 'exec')
import lpc
ob=lpc.new_cage('TestPanel')
ids=lpc.add_line(ob, [(0,0,1),(.8,0,1),(.8,1,1),(0,1,1)], closed=True)
assert len(ob.data.edges)==4 and len(ob.data.polygons)==0
lpc.face(ob,ids)
bpy.context.view_layer.update()
ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
assert len(ev.polygons)==2 and len(ev.vertices)==6
assert sum(abs(v.co.x)<1e-6 for v in ev.vertices)==2
assert abs(ob.dimensions.x-1.6)<1e-5
print('PASS',bpy.app.version_string,lpc.info(ob))
