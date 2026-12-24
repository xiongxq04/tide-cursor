"""Confirm Windows can draw 12 different images from each ANI in frame order."""
import ctypes as c
from struct import pack
from pathlib import Path

import pytest

from cursors import api, load, destroy, gdi, user

ptr, integer = c.c_void_p, c.c_int
make_dc = api(gdi.CreateCompatibleDC,ptr,ptr)
make_image = api(gdi.CreateDIBSection,ptr,ptr,ptr,integer,c.POINTER(ptr),ptr,integer)
select_obj = api(gdi.SelectObject,ptr,ptr,ptr)
delete_dc = api(gdi.DeleteDC,integer,ptr)
delete_obj = api(gdi.DeleteObject,integer,ptr)
draw = api(user.DrawIconEx,integer,ptr,integer,integer,ptr,integer,integer,integer,ptr,integer)
flush = api(gdi.GdiFlush,integer)


@pytest.mark.parametrize("role",["working","wait"])
@pytest.mark.parametrize("n",[32,48])
def test_animated_cursor(role,n):
    path=Path(__file__).resolve().parents[1]/"assets"/f"{role}-{n}.ani"
    handle=load(path,n)
    dc=make_dc(None)
    data=ptr()
    header=pack("<IiiHH6I",40,n,-n,1,32,0,4*n*n,0,0,0,0)
    image=make_image(dc,header,0,c.byref(data),None,0)
    previous=select_obj(dc,image)
    try:
        assert image and data.value and previous
        results=[]
        for frame in range(12):
            c.memset(data,0,4*n*n)
            assert draw(dc,0,0,handle,n,n,frame,None,3)
            flush()
            results.append(c.string_at(data,4*n*n))
        assert len(set(results))==12
        if role == "working":
            assert len({im[4*n*(n//2):] for im in results})==1
            assert len({b"".join(im[4*n*y:4*n*y+2*n] for y in range(n)) for im in results})==1
    finally:
        select_obj(dc,previous)
        delete_obj(image)
        delete_dc(dc)
        destroy(handle)
