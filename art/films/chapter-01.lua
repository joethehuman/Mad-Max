-- Wake, after the lightning. Keep the near knee over the far leg and
-- track the palm from her lap onto the grass beside the heel.
local seam,denim,blue,tip,night,shade,brown,skin,light,gold,edge=palette(
  "0a1222 101e35 15263f 351c1c 18151a 64331f 8c482c b66638 d38448 785124 97612d")
local tones={s=shade,d=tip,b=brown,m=skin,h=light,c=gold,r=edge}
local plate=crop(141)
for n=114,141 do
  canvas(n,"Knees • dark side of the shoe")
  -- This two-line strip had remained registered to the old foot even
  -- after the heel moved. Carry the adjacent turf beneath the new edge.
  for y=142,143 do for x=108,123 do
    pt(x,y,plate:getPixel(x+11,y-2))
  end end
  if n>=116 and n<=122 then
    local x=n==116 and 90 or n==117 and 89 or 88
    shape(denim,{x,132,x+3,131,x+8,132,x+8,136,x,136})
    path(blue,{x,133,x+3,132,x+6,133})
    path(seam,{x+7,133,x+7,136,x+4,137})
  end
end
for n=119,141 do
  canvas(n,"Hands • palm, wrist and cuff")
  if n<124 then
    local x=({59,67,77,84,93})[n-118]
    local y=({127,127,128,127,128})[n-118]
    stamp(x,y,{
      "...ccrrcc.","..scccrrc.","..bmmmmmb.",
      ".smmhhhmm.","smmhmmmmb.", "bmbmmmbmb.","mbbmbmbmb.",
      "bsdmbmbmb.","s.smbmbsb.","..sbsbs.s.","..s.b.b.."
    },tones)
  else
    local x=n==124 and 96 or n==125 and 98 or n==126 and 100 or 101
    stamp(x,129,{
      ".cccrrc.....","sccrrcc.....",".bbmmmm.....",
      ".bmhhmmm....",".bmmhhhmm...","..bmmbmhhmb.",
      "..bmbsbmmmmb","..bsd.bsbbmb","..s.....sssb"
    },tones)
    if n==127 then
      path(brown,{56,134,60,131,63,130})
      path(skin,{57,134,61,131,62,131})
      path(shade,{55,135,58,135,60,133})
    end
    -- Contact shadow on her sneaker, where the palm leaves the cuff.
    ln(x-1,136,x+1,138,hex(0x50322b))
  end
end

-- Carry the hem of the opening close-up and the rolling shoe right
-- through the last two lines. The reference layer retains the old seam.
for n=0,113 do
  if n<23 or n>=108 then
    local base=canvas(n,"Edge • moving hem and soles")
    local left,right=n<23 and 26 or 87,n<23 and 133 or 136
    for x=left,right do
      pt(x,142,base:getPixel(x,141))
      local dx=0
      if n>=108 and x>=103 then dx=-1
      elseif n>=7 and n<=22 and x<60 then dx=1 end
      pt(x,143,base:getPixel(x+dx,141))
    end
  end
end
