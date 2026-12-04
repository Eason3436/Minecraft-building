"""Style-neutral Bedrock structure primitives. Dimensions are X, Y, Z.

Example in a task-specific generator (not a finished building):
    model = StructureBuilder((23, 15, 19), metadata_path, block_version=18168865)
    stone = model.block('stone_bricks')
    model.box(0, 0, 0, 22, 0, 18, stone)
    # Add the actual task-specific architecture and interiors here.
    model.save(work_dir / 'library.mcstructure')
No design, name, output directory or database is hardcoded.

Modify an existing structure instead of starting from scratch:
    model = StructureBuilder.load(source_mcstructure, metadata_path)
Design a detail once and apply it to all four sides with correct state rotation:
    f = Frame(model, origin=(x, y, z), facing='south')   # a = right, h = up, o = outwards
    f.put(a, h, o, model.block('birch_trapdoor', open_bit=True, direction=f.trapdoor('in')))
NBT: uses amulet_nbt when installed, otherwise the bundled pure-Python mini_nbt.
"""
import json
import sys
from pathlib import Path
import numpy as np
try:
    import amulet_nbt as n
except ImportError:                      # 沒有預編譯套件時改用同資料夾的純 Python 實作
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import mini_nbt as n

_OPP = {'south': 'north', 'north': 'south', 'east': 'west', 'west': 'east'}
_VEC = {'east': (1, 0), 'west': (-1, 0), 'south': (0, 1), 'north': (0, -1)}
_RIGHT = {'south': 'east', 'north': 'west', 'east': 'north', 'west': 'south'}   # 從外面面對牆時的右手邊


class Frame:
    """沿牆的局部座標系：a 往右（站在外面面對牆）、h 往上、o 往外（朝觀看者）。

    facing 是牆面朝向（外法線）。同一段細節程式換一個 Frame 就能蓋到另一個立面，
    方向類 state 用下面的輔助函式由局部方向（'out' 'in' 'left' 'right'）換算，
    不必每一面各寫一次，也不會把左右寫反。mirror=True 會把左右對調（做對稱的另一半）。
    """

    def __init__(self, model, origin, facing, mirror=False):
        if facing not in _VEC:
            raise ValueError('facing 要是 south/north/east/west')
        self.model, self.origin, self.facing, self.mirror = model, tuple(origin), facing, mirror
        self.right = _OPP[_RIGHT[facing]] if mirror else _RIGHT[facing]

    def world(self, local):
        """局部方向 → 世界方位名稱。"""
        return {'out': self.facing, 'in': _OPP[self.facing], 'right': self.right, 'left': _OPP[self.right]}[local]

    def xyz(self, a, h, o=0):
        (rx, rz), (ox, oz) = _VEC[self.right], _VEC[self.facing]
        x0, y0, z0 = self.origin
        return x0 + a * rx + o * ox, y0 + h, z0 + a * rz + o * oz

    def put(self, a, h, o, block, **kw):
        self.model.put(*self.xyz(a, h, o), block, **kw)

    def get(self, a, h, o=0):
        x, y, z = self.xyz(a, h, o)
        return int(self.model.blocks[x, y, z])

    def fill(self, a0, h0, o0, a1, h1, o1, block):
        for a in range(min(a0, a1), max(a0, a1) + 1):
            for h in range(min(h0, h1), max(h0, h1) + 1):
                for o in range(min(o0, o1), max(o0, o1) + 1):
                    self.put(a, h, o, block)

    # ---- 方向類 state（值的含義見 references/format-and-pitfalls.md 第 18 條）----
    def stairs(self, high):
        """樓梯 weirdo_direction：高側朝哪個局部方向。"""
        return ['east', 'west', 'south', 'north'].index(self.world(high))

    def trapdoor(self, on):
        """開啟的活板門 direction：板子貼在格子的哪一側（'in' = 貼著牆）。"""
        return ['east', 'west', 'south', 'north'].index(_OPP[self.world(on)])

    def facing_direction(self, toward):
        """facing_direction（帶釉陶瓦、按鈕、物品框、避雷針、末地燭）：朝哪個局部方向。"""
        return {'north': 2, 'south': 3, 'west': 4, 'east': 5}[self.world(toward)]

    def cardinal(self, toward):
        """minecraft:cardinal_direction 的值（世界方位名稱）。"""
        return self.world(toward)

    def axis(self, along='a'):
        """pillar_axis：'a' 沿牆、'o' 垂直牆面。"""
        d = self.right if along == 'a' else self.facing
        return 'x' if d in ('east', 'west') else 'z'


class StructureBuilder:
    def __init__(self, size_xyz, metadata_path, *, block_version):
        self.size=tuple(size_xyz)
        if len(self.size)!=3 or any(type(v)!=int or v<=0 for v in self.size):
            raise ValueError('Specify three positive integer dimensions X, Y, Z')
        meta=json.loads(Path(metadata_path).read_text(encoding='utf8'))
        self.defs={v['name']:v for v in meta['data_items']}
        self.props={v['name']:v for v in meta['block_properties']}
        self.version=block_version;self.palette=[];self.lookup={}
        self.block('air')
        self.blocks=np.zeros(self.size,dtype=np.int32)
        self.secondary=np.full(self.size,-1,dtype=np.int32)
        self.positions=n.CompoundTag()
        self.entities=n.ListTag([],10)

    def block(self,name,**states):
        if ':' not in name:name='minecraft:'+name
        if name not in self.defs:raise ValueError('Unknown block: '+name)
        allowed={p['name'] for p in self.defs[name]['properties']}
        if set(states)-allowed:raise ValueError('Unknown state for '+name)
        values={k:self.props[k]['values'][0]['value'] for k in allowed}
        for k,v in {'pillar_axis':'y','persistent_bit':True,'update_bit':False,'minecraft:vertical_half':'bottom'}.items():
            if k in values:values[k]=v
        values.update(states);tags={}
        for k,v in values.items():
            prop=self.props[k];t=prop['type']
            expected={'bool':bool,'int':int,'string':str}[t]
            if type(v)!=expected or v not in [a['value'] for a in prop['values']]:
                raise ValueError(f'Invalid state {name} {k}={v!r}')
            tags[k]={'bool':n.ByteTag,'int':n.IntTag,'string':n.StringTag}[t](int(v) if t=='bool' else v)
        key=(name,tuple(sorted(values.items())))
        if key not in self.lookup:
            self.lookup[key]=len(self.palette)
            self.palette.append(n.CompoundTag({'name':n.StringTag(name),'states':n.CompoundTag(tags),'version':n.IntTag(self.version)}))
        return self.lookup[key]

    def _check(self,x,y,z,block):
        if any(type(v)!=int or not 0<=v<dim for v,dim in zip((x,y,z),self.size)):
            raise ValueError('Coordinate outside structure')
        if type(block)!=int or not -1<=block<len(self.palette):raise ValueError('Invalid palette index')

    def put(self,x,y,z,block,*,secondary=False):
        self._check(x,y,z,block)
        (self.secondary if secondary else self.blocks)[x,y,z]=block

    def box(self,x0,y0,z0,x1,y1,z1,block,*,secondary=False):
        self._check(x0,y0,z0,block);self._check(x1,y1,z1,block)
        if x0>x1 or y0>y1 or z0>z1:raise ValueError('Reversed bounds')
        (self.secondary if secondary else self.blocks)[x0:x1+1,y0:y1+1,z0:z1+1]=block

    # --- discovery helpers: see which blocks/states exist instead of guessing ---
    def search(self,*keywords):
        """Block names containing every keyword (AND), e.g. search('copper','stairs')."""
        kws=[k.lower() for k in keywords]
        return sorted(n for n in self.defs if all(k in n.lower() for k in kws))

    def describe(self,name):
        """{state: (type, default, allowed values)} for a block; default mirrors block()."""
        if ':' not in name:name='minecraft:'+name
        if name not in self.defs:raise ValueError('Unknown block: '+name)
        out={}
        for p in self.defs[name]['properties']:
            prop=self.props[p['name']];vals=[v['value'] for v in prop['values']]
            default={'pillar_axis':'y','persistent_bit':True,'update_bit':False,'minecraft:vertical_half':'bottom'}.get(p['name'],vals[0])
            out[p['name']]=(prop['type'],default,vals)
        return out

    # --- load an existing .mcstructure so it can be modified in place ---
    @classmethod
    def load(cls, path, metadata_path, *, block_version=None):
        """讀既有結構成為可繼續修改的 StructureBuilder（palette 逐項對官方表重新驗證）。"""
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import mini_nbt as m
        root = m.load(path).compound
        size = tuple(int(v) for v in root['size'])
        st = root['structure']
        src = st['palette']['default']['block_palette']
        self = cls(size, metadata_path, block_version=block_version or int(src[0]['version']))
        remap = np.zeros(len(src) + 1, dtype=np.int32)
        remap[-1] = -1
        for i, p in enumerate(src):
            states = {k: (bool(v) if isinstance(v, m.ByteTag) else str(v) if isinstance(v, m.StringTag) else int(v))
                      for k, v in p['states'].items()}
            remap[i] = self.block(str(p['name']), **states)
        idx = [np.array(layer, dtype=np.int32).reshape(size) for layer in st['block_indices']]
        self.blocks = remap[idx[0]]
        self.secondary = remap[idx[1]]

        def conv(t):                       # mini_nbt tag → 目前使用的 NBT 模組的 tag
            name = type(t).__name__
            if name == 'CompoundTag':
                return n.CompoundTag({k: conv(v) for k, v in t.items()})
            if name == 'ListTag':
                return n.ListTag([conv(v) for v in t], t.element_tag_id)
            return getattr(n, name)(t)
        self.positions = conv(st['palette']['default']['block_position_data'])
        self.entities = conv(st['entities'])
        return self

    # --- how much of the block vocabulary is actually used ---
    def usage(self, region=None):
        """外型種類統計：{'by_shape': {...}, 'nonfull_share': 非整塊比例, 'distinct': 種類數, 'names': [...]}。

        region=(x0,y0,z0,x1,y1,z1) 只統計一個細節帶；整塊比例過高代表只用了方塊的「名字」沒用到「形狀」。
        """
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from block_textures import shape_of
        B = self.blocks
        if region:
            x0, y0, z0, x1, y1, z1 = region
            B = B[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1]
        shapes, names = {}, {}
        for k, c in zip(*np.unique(B, return_counts=True)):
            if k <= 0:
                continue
            name = str(self.palette[int(k)]['name'])[10:]
            if name.startswith('light_block'):
                continue
            names[name] = names.get(name, 0) + int(c)
            sh = shape_of(name)
            shapes[sh] = shapes.get(sh, 0) + int(c)
        total = sum(shapes.values()) or 1
        return {'by_shape': dict(sorted(shapes.items(), key=lambda kv: -kv[1])), 'distinct': len(names),
                'nonfull_share': round(1 - shapes.get('full', 0) / total, 3), 'placed': total,
                'names': sorted(names, key=lambda k: -names[k])}

    # --- self-check: single-block walls are the main source of "AI-looking" builds ---
    def stats(self):
        """palette count, placed block count, and the share of the most-used non-air block."""
        counts={}
        for k in self.blocks.ravel():
            if k:
                name=str(self.palette[int(k)]['name'])[10:];counts[name]=counts.get(name,0)+1
        total=sum(counts.values())
        top=[(name,c,round(c/total,3)) for name,c in sorted(counts.items(),key=lambda kv:-kv[1])[:5]]
        return {'distinct_blocks':len(counts),'palette_variants':len(self.palette)-1,'placed':total,'top_blocks':top,'max_share':top[0][2] if top else 0}

    # --- connection states for panes/bars/walls are not recomputed on structure load ---
    def auto_connect(self, region=None):
        """Fill minecraft:connection_* / wall_connection_type_* from solid neighbours. Call before save().

        region=(x0,y0,z0,x1,y1,z1) 只重算這個範圍。修改既有結構（StructureBuilder.load）時務必給 region，
        只涵蓋自己動過的地方：整棟重算會把原作者手調過的連接狀態一起改掉。
        """
        X,Y,Z=self.size;solid={}
        x0,y0,z0,x1,y1,z1=region or (0,0,0,X-1,Y-1,Z-1)
        def is_solid(k):
            if k<=0:return False
            if k not in solid:
                n=str(self.palette[k]['name'])
                solid[k]=not (any(s in n for s in ('air','_pane','_bars','_wall','glass_pane','fence','carpet','torch','lantern','candle','flower','sapling','grass','fern','water','lava','rail','vine','button','pressure_plate','snow_layer','waterlily','pot','petals','lichen',
                    'light_block','trapdoor','_door','_sign','ladder','scaffolding','banner','lever','bell'))   # 薄片與隱形方塊不會讓玻璃片／牆伸出連接臂
                    or n.endswith(('chain','_rod')))
            return solid[k]
        def is_linkable(k):
            n=str(self.palette[k]['name']) if k>0 else '';return any(s in n for s in ('_pane','_bars','_wall'))
        def is_fence(k):
            n=str(self.palette[k]['name']) if k>0 else '';return n.endswith('_fence') or n.endswith('_fence_gate')
        changed=0
        for x in range(max(0,x0),min(X,x1+1)):
            for y in range(max(0,y0),min(Y,y1+1)):
                for z in range(max(0,z0),min(Z,z1+1)):
                    k=int(self.blocks[x,y,z])
                    if k<=0:continue
                    name=str(self.palette[k]['name']);st=self.palette[k]['states']
                    keys=[s for s in st if s.startswith('minecraft:connection_') or s.startswith('wall_connection_type_')]
                    if not keys:continue
                    new={};fence=name.endswith('_fence')
                    for d,(dx,dz) in {'east':(1,0),'west':(-1,0),'south':(0,1),'north':(0,-1)}.items():
                        nx,nz=x+dx,z+dz
                        nk=int(self.blocks[nx,y,nz]) if 0<=nx<X and 0<=nz<Z else 0
                        # fences (26.x+ carry connection_* states) link to fences/gates and solids only
                        link=is_solid(nk) or (is_fence(nk) if fence else is_linkable(nk))
                        if 'minecraft:connection_'+d in st:new['minecraft:connection_'+d]=link
                        elif 'wall_connection_type_'+d in st:
                            above=int(self.blocks[x,y+1,z]) if y+1<Y else 0
                            new['wall_connection_type_'+d]=('tall' if is_solid(above) or is_linkable(above) else 'short') if link else 'none'
                    if 'wall_post_bit' in st:
                        links=[v for kk,v in new.items() if v not in (False,'none')]
                        ew=new.get('wall_connection_type_east','none')!='none' and new.get('wall_connection_type_west','none')!='none'
                        ns=new.get('wall_connection_type_north','none')!='none' and new.get('wall_connection_type_south','none')!='none'
                        above=int(self.blocks[x,y+1,z]) if y+1<Y else 0
                        new['wall_post_bit']=not((ew and len(links)==2) or (ns and len(links)==2)) or is_solid(above)
                    cur={kk:({'bool':lambda v:bool(int(v)),'int':lambda v:int(v),'string':str}[self.props[kk]['type']])(v) for kk,v in st.items()}
                    cur.update(new)
                    nk=self.block(name,**cur)
                    if nk!=k:self.blocks[x,y,z]=nk;changed+=1
        return changed

    def save(self,path,origin=(0,0,0)):
        if len(origin)!=3 or any(type(v)!=int for v in origin):raise ValueError('Invalid origin')
        def ints(values):return n.ListTag([n.IntTag(int(v)) for v in values],3)
        root=n.NamedTag(n.CompoundTag({'format_version':n.IntTag(1),'size':ints(self.size),
          'structure':n.CompoundTag({'block_indices':n.ListTag([ints(self.blocks.ravel()),ints(self.secondary.ravel())]),
          'entities':self.entities,'palette':n.CompoundTag({'default':n.CompoundTag({'block_palette':n.ListTag(self.palette,10),
          'block_position_data':self.positions})})}),'structure_world_origin':ints(origin)}))
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(root.to_nbt(compressed=False,little_endian=True))
        return path
