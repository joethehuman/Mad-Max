-- Shared opaque native-pixel tools. All geometry is painted into editable Aseprite cels.
local pc=app.pixelColor
function hex(n) return pc.rgba((n>>16)&255,(n>>8)&255,n&255,255) end
function palette(s) local r={} for v in s:gmatch("%x+") do r[#r+1]=hex(tonumber(v,16)) end return table.unpack(r) end
function box(x,y,r,b,c)
  x=math.max(0,math.floor(x));r=math.min(img.width-1,math.floor(r))
  y=math.max(0,math.floor(y));b=math.min(img.height-1,math.floor(b))
  if r>=x and b>=y then img:clear(Rectangle(x,y,r-x+1,b-y+1),c) end
end
function pt(x,y,c) if x>=0 and x<img.width and y>=0 and y<img.height then img:drawPixel(x,y,c) end end
function ln(x,y,u,v,c,w)
  w=w or 1
  if y==v then box(math.min(x,u),y,math.max(x,u),y+w-1,c);return end
  if x==u then box(x,math.min(y,v),x+w-1,math.max(y,v),c);return end
  local d=math.max(math.abs(u-x),math.abs(v-y))
  for i=0,d do local a=math.floor(x+(u-x)*i/d+.5);local b=math.floor(y+(v-y)*i/d+.5);if w==1 then pt(a,b,c) else box(a,b,a+w-1,b+w-1,c) end end
end
function poly(p,c)
  local lo,hi=img.height,-1
  for i=2,#p,2 do lo=math.min(lo,p[i]);hi=math.max(hi,p[i]) end
  for y=math.max(0,lo),math.min(img.height-1,hi) do
    local cut={};local j=#p-1
    for i=1,#p,2 do local a,b=p[i+1],p[j+1]
      if (a<=y and b>y) or (b<=y and a>y) then cut[#cut+1]=p[i]+(y-a)*(p[j]-p[i])/(b-a) end;j=i
    end
    table.sort(cut);for i=1,#cut-1,2 do box(math.ceil(cut[i]),y,math.floor(cut[i+1]),y,c) end
  end
end
function oval(x,y,rx,ry,c)
 for i=-ry,ry do local a=math.floor(rx*math.sqrt(1-(i/ry)^2)+.25);box(x-a,y+i,x+a,y+i,c) end
end
function txt(x,y,s,c,z)
  z=z or 1
  for i=1,#s do local g=glyph[s:sub(i,i)]
    if g then for j=0,6 do local b=tonumber(g:sub(j*2+1,j*2+2),16)
      for k=0,4 do if b&(16>>k)~=0 then box(x+k*z,y+j*z,x+(k+1)*z-1,y+(j+1)*z-1,c) end end end end
    x=x+6*z end
end
function layer(name)
 local l=sprite:newLayer();l.name=name;img=Image(sprite.width,sprite.height,ColorMode.RGB);img=sprite:newCel(l,1,img).image;return l
end
