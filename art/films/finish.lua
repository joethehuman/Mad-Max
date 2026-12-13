-- Re-author the transparent finishing layers in Aseprite. The original
-- full-colour RGB atlas is never overwritten. Frame N+1 = master cel N,
-- regardless of timing or the cartridge's current exposure selection.
local root,scene=app.params.root,app.params.scene
local folder=root.."/art/films/v3/"..scene.."/"
dofile(root.."/art/draw.lua")
local function read(name)
  local f=assert(io.open(folder..name,"rb"));local s=f:read("*a");f:close();return s
end
local edit=json.decode(read("native.json"))
local atlas=Image{fromFile=folder.."rgb.png"}
local count=tonumber(app.params.count)
sprite=Sprite(160,144,ColorMode.RGB)
for i=2,count do sprite:newEmptyFrame() end
local ref=sprite.layers[1]
ref.name="Original • show to compare";ref.isVisible=false
for k,n in ipairs(edit.frames) do sprite.frames[n+1].duration=edit.ticks[k]*4389/262144 end
function crop(n)
  return Image(atlas,Rectangle((n%8)*160,(n//8)*144,160,144))
end
local layers={}
function canvas(n,label)
  local l=layers[label]
  if not l then l=sprite:newLayer();l.name=label;layers[label]=l end
  local base=ref:cel(n+1)
  if not base or n==0 then
    if base then sprite:deleteCel(base) end
    base=sprite:newCel(ref,n+1,crop(n))
  end
  local cel=l:cel(n+1) or sprite:newCel(l,n+1,Image(160,144))
  img=cel.image
  return base.image
end
function path(c,p)
  for i=1,#p-2,2 do ln(p[i],p[i+1],p[i+2],p[i+3],c) end
end
function shape(c,p)
  poly(p,c);path(c,p);ln(p[1],p[2],p[#p-1],p[#p],c)
end
function stamp(x,y,rows,colors)
  for j,r in ipairs(rows) do
    for k=1,#r do
      local c=colors[r:sub(k,k)]
      if c then pt(x+k-1,y+j-1,c) end
    end
  end
end
function rnd(a) return math.floor(a+.5) end
dofile(root.."/art/films/"..scene..".lua")
sprite:saveAs(folder.."finish.aseprite")
