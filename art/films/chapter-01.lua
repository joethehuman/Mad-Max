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

-- Sunset. A continuous warm edge keeps the small hands distinct from
-- the moving tree line. The two cuffs rise one or two pixels apart.
local lift={d=hex(0x341c20),s=hex(0x83422a),m=hex(0xd7844b),h=hex(0xffbc75)}
local low,high=crop(23),crop(54)
for _,p in ipairs({{23,87,85},{26,85,84},{28,84,82},{31,82,81},{34,81,79},
    {36,79,78},{39,76,75},{42,73,72},{44,71,70},{46,69,67},{48,67,65},
    {51,63,62},{53,61,60},{54,61,59}}) do
  local n,left,right=table.unpack(p)
  canvas(n,"Rise • knuckles in sunset")
  -- Clear the old dangling fingertips against the still tree canopy.
  for j=left+1,left+7 do for i=58,68 do
    pt(i,j,j<67 and low:getPixel(i-4,j) or high:getPixel(i,j))
  end end
  stamp(n==23 and 61 or 60,left,{
    "...smm.","..mhhms",".mhmmsd",".hmsds.","smsd...","dsd...."
  },lift)
  stamp(n==23 and 96 or 97,right,{
    ".mms...",".mhhm..","dsmhhm.","dsdsmh.","...dsm.","....dd."
  },lift)
end

-- Keep the original silhouette through the turn. Repair just the break
-- at the sleeve and the changing highlights as the fingers open.
local edge,umber,skin,light,cuff=palette("482619 542919 602f17 6d351a 1b3023")
for _,pair in ipairs({{77,0},{78,-5}}) do
  local n,dy=table.unpack(pair)
  canvas(n,"Reach • wrist into sleeve")
  ln(50,42+dy,52,43+dy,edge)
  ln(51,43+dy,53,44+dy,edge)
  ln(59,44+dy,62,41+dy,edge)
  pt(62,42+dy,edge)
  ln(58,44+dy,60,44+dy,edge)
  ln(53,45+dy,58,45+dy,edge)
  ln(54,46+dy,57,46+dy,edge)
  ln(53,47+dy,58,47+dy,cuff)
  local dx=n==77 and 0 or -1
  ln(55+dx,27+dy,55+dx,29+dy,light)
  ln(57+dx,31+dy,60+dx,31+dy,edge)
end
for _,pair in ipairs({{79,0},{80,-4}}) do
  local n,dy=table.unpack(pair)
  canvas(n,"Reach • wrist into sleeve")
  ln(53,36+dy,55,36+dy,edge)
  ln(54,37+dy,54,38+dy,edge)
  ln(61,36+dy,63,34+dy,edge)
  ln(62,35+dy,63,35+dy,edge)
  ln(53,37+dy,53,39+dy,cuff)
  ln(54,39+dy,61,39+dy,cuff)
  box(62,40+dy,64,42+dy,cuff)
  local top=n==79 and 11 or 8
  ln(60,top,61,top,light)
  ln(59,top,59,top+6,edge)
  ln(60,top+2,60,top+6,skin)
  local knuckle=n==79 and 17 or 15
  ln(48,knuckle-4,48,knuckle,umber)
  ln(49,knuckle-4,49,knuckle+2,skin)
  ln(53,knuckle-6,54,knuckle,skin)
  ln(45,knuckle+1,49,knuckle+5,umber)
end
canvas(81,"Reach • wrist into sleeve")
ln(54,30,59,30,edge)
ln(54,31,59,31,edge)
ln(55,32,57,32,edge)
ln(62,28,62,30,edge)
box(63,29,65,31,cuff)
local clouds=crop(58)
ln(66,32,67,32,clouds:getPixel(69,32))
ln(58,4,58,6,light)
ln(59,4,59,6,light)
ln(58,7,58,13,skin)
ln(51,5,53,12,skin)
ln(45,9,49,16,skin)
ln(41,15,46,18,umber)
ln(40,17,45,20,edge)

-- A tiny pink fleck in the source sky jumps between the fingertips
-- as the hand arrives. Match the neighboring patch of dusk.
for _,n in ipairs({76,77,78,79,80,81}) do
  canvas(n,"Reach • fleck beside the fingertip")
  box(63,5,67,8,clouds:getPixel(68,6))
end
