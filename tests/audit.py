"""Report evaluated scene and shell metrics without editing the source."""
import bpy
import bmesh

deps = bpy.context.evaluated_depsgraph_get()
objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
counts = {o.name: len(o.evaluated_get(deps).data.loop_triangles) for o in objects}
print('Triangles by object', counts)
print('Mesh objects', len(counts), 'Total triangles', sum(counts.values()))
body = bpy.context.scene.objects['bodyshell']
mesh = bmesh.new()
try:
    mesh.from_object(body, deps)
    mesh.transform(body.matrix_world)
    duplicates = bmesh.ops.find_doubles(mesh, verts=list(mesh.verts), dist=0.0001)
    print('Quads', sum(len(f.verts) == 4 for f in mesh.faces))
    print('N-gons', sum(len(f.verts) > 4 for f in mesh.faces))
    print('Duplicates within 0.1 mm at metre scale', len(duplicates['targetmap']))
    print('Boundary edges', sum(e.is_boundary for e in mesh.edges))
    print('Other non-manifold edges', sum(not e.is_manifold and not e.is_boundary for e in mesh.edges))
finally:
    mesh.free()
