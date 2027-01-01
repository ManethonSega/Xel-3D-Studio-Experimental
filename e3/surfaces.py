"""Order-independent sampled distance between archived triangulations."""
import math,tempfile
from pathlib import Path
import numpy as np
from vtkmodules.vtkCommonDataModel import vtkStaticCellLocator
from vtkmodules.vtkIOGeometry import vtkSTLReader
from vtkmodules.vtkCommonCore import reference

def distance(tri,blob):
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/'target.stl'
        path.write_bytes(blob)
        reader=vtkSTLReader()
        reader.SetFileName(str(path))
        reader.Update()
        if reader.GetOutput().GetNumberOfCells()<=0:raise ValueError('empty STL surface')
        locator=vtkStaticCellLocator()
        locator.SetDataSet(reader.GetOutput())
        locator.BuildLocator()
        verts=tri.reshape(-1,3)
        mids=(tri+np.roll(tri,1,axis=1)).reshape(-1,3)/2
        pts=np.unique(np.vstack([verts,mids,tri.mean(axis=1)]),axis=0)
        cid,sub,d2=reference(0),reference(0),reference(0.)
        closest=[0.,0.,0.]
        worst=0.
        for point in pts:
            locator.FindClosestPoint(point,closest,cid,sub,d2)
            if int(cid)<0 or not math.isfinite(float(d2)):raise ValueError('invalid distance')
            worst=max(worst,float(d2))
        return math.sqrt(worst)

def compare_meshes(left,right,decode):
    return max(distance(decode(left),right),distance(decode(right),left))
