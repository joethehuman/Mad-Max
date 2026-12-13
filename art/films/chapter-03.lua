-- Gym. Lock the shoe that's touching the floor during the compression.
-- The far sneaker is in shadow behind the planted foot, then steps out at
-- 82. The contact hand spreads, takes the weight, lifts and swings forward.
local line,shadow,dark,warm,skin,light,rim=palette("211120 51222a 833a25 b46035 dd8246 ee9d56 f7ba74")
local inks={o=line,s=shadow,b=dark,w=warm,m=skin,h=light,l=rim}
local blue,navy,deep,cuff,blueLight,lemon=palette("0d2a4d 0b1b39 070e21 114573 1a5281 d1a250")
local floor=crop(31)
local weight=crop(74)
local release=crop(64)
local up=crop(82)
local empty=crop(177)
local arc=crop(18)
local function copy(base,x1,y1,x2,y2)
  for y=y1,y2 do for x=x1,x2 do pt(x,y,base:getPixel(x,y)) end end
end
local function down(x,y)
  stamp(x,y,{
    "......bmmmw...",".....bwmhhmb..","....bwmhhhhw..","...bwmhhhmmw..",
    "..bwmhhmmmwmb.",".wmhmwwmwbswmw","whmwmmwmb..sbb",
    "bssbwwbmw.....","...ws.bws.....","......bs......"
  },inks)
end
local function lifting(x,y)
  stamp(x,y,{
    "....bmmmw...","...bwmhhmw..","..bwmhhhhw..","..bmhhhmmmw.",
    ".bwhmmmmwbmb",".wmhmwmwbswm","bmwmmwmb..sb","wwbwwbwb....",
    "sb.msbws....","...b..b....."
  },inks)
end
local function swing(x,y)
  stamp(x,y,{
    ".bwmmw...","bwmhhmw..","bwmhhhmw.","bwmmhhhmw",
    "bwmmmmmwb","swmmmmwbw","sbwmwmbsb",".bwwbwb..",
    ".bwwbwb..",".swwbwb..","..wbbs...","..b......"
  },inks)
end
for n=16,81 do
  canvas(n,"Max • contact shadow and anchored feet")
  if n<54 then
    if n==16 or n>=44 then
      copy(release,6,122,23,137)
    end
    if n<24 then
      copy(release,4,125,23,137)
      copy(floor,23,122,39,137)
      copy(floor,39,127,44,137)
      copy(floor,44,130,61,137)
      copy(floor,48,128,59,129)
    end
    -- A sliver of the far shoe, shaded under her bent knee.
    copy(weight,35,122,41,127)
    copy(weight,37,127,44,129)
  else
    -- Preserve the heel behind the knee; light from the floor belongs
    -- under the shoe, never on the trouser leg.
    copy(release,5,119,26,137)
    copy(weight,24,121,27,137)
    copy(weight,27,121,42,137)
    copy(weight,43,126,51,137)
    copy(weight,50,130,65,137)
    if n<77 then
      copy(weight,51,126,52,130)
      copy(empty,53,128,65,130)
      if n>=62 then
        copy(empty,53,120,65,131)
        copy(weight,43,118,52,126)
        shape(navy,{48,114,52,113,57,117,58,122,56,126,51,127})
        shape(deep,{48,122,52,125,56,125,55,128,48,128})
      end
    else
      copy(up,37,117,65,130)
      copy(empty,45,121,65,131)
      ln(44,121,44,126,line)
    end
  end
  canvas(n,"Max • bracing palm and follow-through")
  if n==16 then
    for y=99,116 do for x=10,22 do
      pt(x,y,arc:getPixel(x+2,y+6))
    end end
    path(cuff,{13,100,15,96,16,96,14,100})
    ln(18,95,16,102,hex(0xb79854),2)
    lifting(8,117)
  elseif n<44 then
    down(10,125)
  elseif n<54 then
    lifting(10,124-math.floor((n-44)*.6))
  elseif n<=61 then
    local x=14+rnd((n-54)^1.6*.56)
    copy(release,8,119,x-1,125)
    if n>=58 then
      shape(blue,{x-3,115,x+1,114,x+6,119,x+4,120,x,120})
      ln(x-2,115,x+1,117,hex(0xa58846),2)
      ln(x-4,118,x-1,118,blue)
    end
    path(cuff,{x+1,119,x+5,119})
    ln(x+1,120,x+6,120,navy)
    swing(x+1,120)
  else
    -- The wrist stays inside the dark blue cuff through the arc.
    local keys={{62,31,119},{64,35,119},{67,42,120},{69,47,120},
      {71,52,120},{74,53,118},{78,48,115},{81,43,111}}
    local x,y
    for j=1,#keys-1 do
      local p,q=keys[j],keys[j+1]
      if p[1]<=n and n<=q[1] then
        local t=(n-p[1])/(q[1]-p[1])
        x=rnd(p[2]*(1-t)+q[2]*t)
        y=rnd(p[3]*(1-t)+q[3]*t)
      end
    end
    shape(blue,{x-6,y-6,x,y-7,x+5,y-1,x+1,y+2})
    local x0,y0=x-4,y-6
    if n>=70 then x0,y0=x-4,y-7 end
    ln(x0,y0,x,y-2,hex(0xa88749),2)
    ln(x0+1,y0,x+1,y-2,lemon)
    ln(x,y,x+5,y-2,navy,2)
    swing(x+1,y+1)
  end
end
-- Her free hand drops as she turns to face the hallway. Preserve the
-- splayed silhouette of her raised hand, which reads in every exposure.
local wall=hex(0x100f21)
local clear=crop(46)
for n=0,30 do
  canvas(n,"Eleven • resting hand")
  copy(clear,64,76,79,86)
  if n<26 then
    local d=n<20 and 0 or (n-19)//2
    box(70,78,78,85,wall)
    pt(78,76,wall);pt(79,76,wall)
    stamp(68+d,76,{
      ".....bwmmb.","....bwmhmb.","...bwmhmwb.",
      "..bwmhmwbw.","..wmmwwbsw.",".bwmwbw.sbw",
      ".wwbwbs..sb","bw.bw......","s..bs......"
    },inks)
  end
end

-- A planted foot reads even at the instant she crosses Eleven. Keep
-- separate soles, a firm ankle and one toe on the pushing leg.
local braced=crop(92)
for n=93,105 do
  canvas(n,"Max • push-off")
  copy(braced,52,108,70,132)
end
for n=106,121 do
  local source=canvas(n,"Max • push-off")
  local x,y
  if n<110 then x=53-(n-106);y=120
  elseif n<113 then x=46;y=117
  elseif n<116 then x=45;y=119
  else x=43;y=121 end
  for v=y-1,129 do for u=x-2,67 do
    if app.pixelColor.rgbaR(source:getPixel(u,v))>73 then pt(u,v,empty:getPixel(u,v)) end
  end end
  shape(navy,{x+1,y-3,x+6,y-4,x+6,y+1,x+1,y+1})
  -- The shadowed sneaker is the one already painted in the braced pose.
  for v=0,9 do for u=-1,11 do
    local c=braced:getPixel(55+u,120+v)
    if (v>0 or u<0 or u>6) and (v<8 or u<=10) then pt(x+u,y+v,c) end
  end end
end
for n=126,128 do
  canvas(n,"Max • passing leg behind Eleven")
  -- Her other leg is now occluded by Eleven.
  copy(empty,74,92,94,127)
end

-- Eleven keeps watching Vecna as Max crosses behind her. Her eyes
-- settle before her head does. Two open shapes voice "Run, Max!" and
-- relax back into the held pose. Keep the light in the nearer eye.
local faceInk,iris,crease,lip,shade,skin,lit,white=
  palette("321b21 552522 783125 963c29 c0683a e48f58 f3ab69 f2bf91")
local face={x=faceInk,b=iris,c=crease,r=lip,s=shade,m=skin,l=lit,w=white}
for n=25,217 do
  canvas(n,"Eleven • eyes on the doorway")
  local x=n==25 and 92 or n<33 and 94 or 95
  stamp(x,26,{
    ".cbs....sc",
    "sbbbc..sxb",
    "swxxm..wxb",
    "mlbsm..lbc",
    "mmmmmlssm."
  },face)
  pt(x+7,31,shade)
  pt(x+6,31,lit)
  if n==25 then
    pt(95,30,skin);pt(100,29,skin)
  end
  canvas(n,"Eleven • Run, Max!")
  local u=x+3
  if n>=78 and n<92 then
    stamp(u,32,{"mmssm","msxxs","mmccm","mmll."},face)
  elseif n>=97 and n<113 then
    stamp(u,32,{"msrcs","rxxxc","srrsm",".mlm."},face)
  elseif n>=113 and n<119 then
    stamp(u,32,{"mmssm","scwbc","mmsmm","..l.."},face)
  elseif n>=92 and n<97 then
    stamp(u,32,{"mmmmm","msbcs","mmmmm"},face)
  else
    stamp(u,32,{"mmmmm","sccsm","mmlmm"},face)
  end
end
-- Avoid an unconnected speck in the center of the casting palm.
for n=36,217 do
  local base=crop(n)
  canvas(n,"Eleven • casting palm")
  pt(139,37,base:getPixel(138,37))
end

-- The first eight exposures are fast, but both arms and the ponytail
-- must still follow the weight of the fall. Paint the visible side of
-- each forearm through the arc to the instant the hand takes the floor.
local cuffRib,cuffEdge,stripe=palette("0b1e3e 122f50 b69954")
local function reach(x,y)
  stamp(x,y,{
   "..bw.......",
   ".bmw.......",
   "bwmmwmmmwb.",
   "wmmhhmmwbb.",
   "wmmmmmmmmmb",
   "bwwwwwwbbb.",
   ".bbwwwmmw..",
   ".....bbbb.."
  },inks)
end
local function sleeve(x1,y1,x2,y2,xt,yt)
  -- The upper edge of the far sleeve is lit. The cuff contracts
  -- one pixel on both sides where it meets the base of the hand.
  shape(navy,{x1,y1,x2,y2,xt+1,yt,xt,yt+5,x2-2,y2+8,x1,y1+8})
  shape(cuff,{x1,y1,x2,y2,xt-1,yt,xt-1,yt+4,x2-2,y2+6,x1,y1+4})
  path(blueLight,{x1,y1+2,x2-1,y2+3,xt-2,yt+3})
  path(stripe,{x1,y1,x2,y2,xt-2,yt})
  path(cuffRib,{xt-1,yt,xt-2,yt+4,xt-2,yt+5})
end
for _,p in ipairs({
  {0,38,5,44,6,48,7}, {1,39,7,46,8,50,8},
  {3,41,10,47,11,51,11},{5,42,15,49,17,53,18},
  {7,37,20,49,22,55,25},{9,42,41,51,46,55,49}
}) do
  local n,x,y,u,v,w,h=table.unpack(p)
  canvas(n,"Max • sleeves in flight")
  sleeve(x,y,u,v,w,h)
  if n<7 then reach(w,h-2)
  else
    stamp(w-1,h,{
        "...bw......","..wmmw.....",".bmhmmw....","bmmhhmmwb..",
        ".wmmmmmmmw.","..bwwmwwbw.","...bwmmmb..",".....bwwmb.",
        ".......bb.."
    },inks)
  end
end
canvas(11,"Max • sleeves in flight")
shape(navy,{49,54,53,52,58,60,59,64,53,66,49,59,47,56})
shape(cuff,{49,52,52,52,57,60,58,63,54,64,51,58})
path(stripe,{45,49,52,52,57,61})
path(cuffRib,{52,64,58,62,58,63,53,65})
swing(53,64)
canvas(13,"Max • sleeves in flight")
shape(navy,{51,73,54,73,58,79,60,89,54,90,50,80})
shape(cuff,{52,73,54,73,57,78,59,87,55,88,53,79})
path(stripe,{48,69,54,73,57,78,59,87})
path(cuffRib,{54,88,59,87,59,88,54,89})
swing(54,89)

-- Near arm. Foreshorten the forearm where it comes down toward us.
canvas(9,"Max • sleeves in flight")
shape(navy,{0,31,9,36,18,38,13,45,0,41})
shape(cuff,{0,32,10,36,17,38,12,43,0,39})
path(blueLight,{0,33,8,37,14,38})
path(stripe,{0,32,9,36,20,38})
canvas(11,"Max • sleeves in flight")
shape(navy,{0,45,15,46,15,54,0,54})
shape(cuff,{0,46,16,46,15,52,0,51})
path(blueLight,{0,47,15,48})
path(stripe,{0,45,15,46,23,46})
canvas(13,"Max • sleeves in flight")
shape(navy,{5,72,12,69,14,75,11,81,10,91,3,92,2,80})
shape(cuff,{6,72,11,70,12,74,9,81,9,89,4,90,4,80})
path(blueLight,{18,69,9,72,6,78,6,88})
path(stripe,{28,65,17,67,7,70,3,78,3,89})
path(lemon,{28,65,19,67,9,69,6,71,3,76})
path(cuffRib,{3,89,10,88,10,90,3,91})
-- Turn her near hand palm-down in advance of the landing.
lifting(1,90)
path(cuff,{5,85,6,88,9,89})
path(blueLight,{15,69,10,70,5,76,5,84})
path(cuffRib,{53,79,54,84,54,87})
path(blueLight,{49,71,53,74,56,79,57,85})

local hairEdge,hairDeep,hair,hairLit,hairTip=palette("361731 591821 87211a ab381a c65420")
local function lock(x,y,pts)
  for k=1,#pts,2 do pts[k]=pts[k]+x;pts[k+1]=pts[k+1]+y end
  return pts
end
local function tail(x,y)
  shape(hairEdge,lock(x,y,{-1,2,-5,2,-11,-1,-15,-8,-14,-13,-11,-17,-9,-12,-5,-11,0,-8,3,-4,2,-1}))
  shape(hairDeep,lock(x,y,{0,1,-6,1,-11,-2,-14,-7,-13,-13,-10,-14,-5,-10,-1,-9,2,-5}))
  shape(hair,lock(x,y,{-1,-1,-7,-1,-10,-4,-13,-10,-11,-16,-10,-12,-4,-10,1,-6}))
  shape(hairLit,lock(x,y,{-2,-4,-9,-6,-12,-10,-11,-13,-7,-10,-4,-10,0,-6}))
  path(hairTip,lock(x,y,{-11,-14,-10,-11,-7,-9,-3,-8,-1,-6}))
  path(hair,lock(x,y,{-5,0,-12,-1,-15,-3}))
  path(hairDeep,lock(x,y,{-6,1,-13,0,-16,-3}))
  path(hairEdge,lock(x,y,{-2,2,-1,-2,1,-5,4,-6}))
end
canvas(11,"Max • tail following the arc");tail(26,31)
path(hairLit,{13,22,14,25,18,28,22,29})
path(hairDeep,{12,20,13,17,15,15})
path(hair,{14,19,17,23,19,24})
canvas(13,"Max • tail following the arc")
shape(hairEdge,{30,48,25,51,17,49,14,45,13,40,16,35,18,38,27,38,32,41,34,45})
shape(hairDeep,{30,47,24,50,18,48,14,45,14,39,16,37,19,40,27,39,33,43})
shape(hair,{30,44,25,47,20,46,16,43,15,38,18,39,23,39,28,39,32,42})
shape(hairLit,{29,42,26,44,20,43,17,41,16,36,18,38,24,39,28,39})
path(hairTip,{19,39,24,40,28,40,29,41})
path(hairDeep,{23,47,16,46,12,43})
path(hair,{17,41,23,43,27,42})
path(hairEdge,{29,48,30,44,33,41,36,42})

-- At this distance the whole eye is four pixels wide. Follow the
-- nearer pupil beneath Max's fringe. Close the lid on impact and lift
-- it before her head as she looks up at Eleven.
local cheek,brow,pupil,hazel,glint,flush,shine,lip=palette(
    "e09056 6c281a 34191e 693223 f5cb9a c46d3e f6ad66 963821")
local eye={m=cheek,h=hazel,b=brow,x=pupil,w=glint,c=flush,l=shine,s=lip}
local eyes={
  {5,30,4},{7,32,9},{9,34,29},{11,37,37},{13,41,57},{16,46,71},
  {18,47,76},{21,47,79},{25,47,80},{31,47,81},{37,46,80},{43,44,76},
  {46,43,71},{48,42,67},{51,41,64},{54,40,63},{56,40,63},{60,40,63},
  {64,41,65},{67,44,68},{69,46,68},{71,49,69},{74,56,70},{78,56,63},
  {82,55,52},{85,53,40},{89,54,31},{92,53,27},{95,52,26},{97,52,26},
  {103,53,26}
}
for _,p in ipairs(eyes) do
  local n,x,y=table.unpack(p)
  canvas(n,"Max • impact and eyeline")
  if n>=18 and n<43 then
    stamp(x-2,y-1,{"cbhh","mhbb","mmcc"},eye)
    if n<=25 then ln(x+4,y,x+5,y,brow) end
  else
    if n>=48 then
      stamp(x-3,y-2,{".bhb.",".wxxc","mlhh.","..c.."},eye)
    else
      stamp(x-3,y-2,{".bhh.","chwxb",".mlhc"},eye)
    end
    if n==5 or n==7 then
      pt(x+5,y-1,pupil);pt(x+5,y,hazel)
    end
    if n==16 then pt(x+5,y-1,hazel) end
    if n>=46 and n<=97 then
      pt(x+4,y+2,flush)
      pt(x+3,y+1,shine)
    end
  end
  if n>=16 and n<=43 then
    local dy=(n==16 or n==18) and 5 or 3
    ln(x+1,y+dy,x+3,y+dy,lip)
    if n>=21 then ln(x+1,y+dy+1,x+2,y+dy+1,cheek) end
    pt(x+3,y+dy-1,flush)
  elseif n>=46 then
    stamp(x+1,y+4,{"bbc","ml."},eye)
  elseif n>=5 and n<16 then
    stamp(x+2,y+4,{"sbs","bhb","css"},eye)
  end
end

-- High-tops turn out at the last moment. Carry the lace tabs from
-- the instep into the crouch. The second shoe turns away first.
local trim,rubber,tread,grey,sand,warmWhite,chalk=palette(
  "301c28 624239 936955 b88b67 d5ad88 e6c29b f8d6ad")
local shoe={o=trim,h=rubber,t=tread,g=grey,s=sand,w=warmWhite,l=chalk}
local far={o=trim,h=trim,t=rubber,g=tread,s=grey,w=sand,l=warmWhite}
local heel={
  "...hh.......",
  "..tgt.......",
  ".twsgh......",
  ".gwssthh....",
  ".gswwggtth..",
  ".tgwwssggh..",
  ".hgwwssgt...",
  ".hgswwsgth..",
  "..tgwssgst..",
  "..tgwwsgth..",
  "..hgwwsssg..",
  "..hgwwsgtt..",
  "..htswwwwsh.",
  "...tgwwwwsh.",
  "...htgssssh.",
  "....httgth..",
  ".....hhh...."
}
local toe={
  ".hhh.........",
  "tssgthhhh....",
  "gwssggggth...",
  "tgsssssgt....",
  "hgwssswwth...",
  ".tgwwwsggth..",
  ".hgwwsssgst..",
  "..tgwwwsgth..",
  "..hgswwsssg..",
  "..htswwwgth..",
  "...hgwwwssst.",
  "....tgwwwwst.",
  "....htswwsst.",
  ".....htgggth.",
  "......hhhhh.."
}
for _,q in ipairs({{0,8,69,22,80},{1,10,76,25,88},{3,11,82,27,94},
                     {5,15,94,30,104},{7,19,104,32,110}}) do
  local n,x,y,u,v=table.unpack(q)
  canvas(n,"Max • high-tops")
  stamp(u,v,toe,far)
  if n<5 then stamp(x,y,heel,shoe)
  else
    stamp(x,y,toe,shoe)
    if n==7 then
      ln(x+1,y-1,x+5,y-1,navy)
      ln(x+3,y+14,x+8,y+15,rubber)
    end
  end
end
canvas(9,"Max • high-tops")
stamp(33,116,{"..tt.......",".hggthhh...",".tsssgtt..",".gssggggh.",
        ".hsswwgth..","..tgwwgssh","..hgsswwst","...ttsgggh",
        "....httthh",".....hhhh."},far)
stamp(23,116,{"..tt.......",".hsgt......",".gswsgtggh.",".gwwssswt...",
         ".twswwwggt.",".hgwwwsgwth","..gwwssgtgt.","..tgwwsswst.",
         "..htgwwsgsst.","...htswwwwssh","...htgwwlllssh",
         "....htgsssssgh",".....httgggth.","......hhhhhh."},shoe)
for _,n in ipairs({11,13}) do
  canvas(n,"Max • high-tops")
  stamp(24,123,{"..thh..........",".tssgthh.......","hgwssswwgth....",
        "hgwssswwgst....","twwwssgggttt...","hgswwssswgsth..",
        ".tgwwssgggwggh.",".htgwswwwlllwt.","..htgsswwwwssh.",
        "...httgggssgth.",".....hhhhhht.."},shoe)
end

-- A few slanted lace stitches hold through the compression. Put this
-- layer below the fingers so they occlude the laces as she stands up.
for n=16,109 do
  local x,y=24,124
  if n>=64 and n<75 then x=25
  elseif n>=75 then x,y=26,123 end
  canvas(n,"Max • planted sneaker")
  stamp(x,y,{
    "..tt..h......",
    ".gswsggth....",
    ".gwlswwwgt...",
    ".gwssgttggh..",
    ".tsswswwgst..",
    ".hggwwsggwwt.",
    "..htgsswwllwg",
    "....htggssssg",
    "......tggggh."
  },shoe)
end
local laces,contact
for _,layer in ipairs(sprite.layers) do
  if layer.name=="Max • planted sneaker" then laces=layer end
  if layer.name=="Max • bracing palm and follow-through" then contact=layer end
end
laces.stackIndex=contact.stackIndex
