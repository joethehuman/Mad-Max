-- One continuous grip. The little finger is foreshortened behind the ring
-- finger. The pad slips first, the longer fingers stay on the ledge.
-- The second drawing matches the gesture in reverse on the cold stone.
local fire={palette("481c19 642318 823317 9e441d b85a26 cd6a2e e5843b f59f4b")}
local cave={palette("311a1d 4c251b 6a301e 7c3f26 8f4c2c 9e5932 b67141 c48250")}
local poses={
 --             root   back of joint   fold      nail     pad    near contour
 {230,  94,53, 115,52, 122,54, 130,66, 131,71, 128,73, 127,69, 117,55, 110,55},
 {236,  94,53, 115,52, 123,54, 131,65, 131,70, 128,72, 127,68, 118,55, 110,55},
 {241,  94,53, 115,52, 123,54, 130,64, 130,69, 127,71, 124,67, 118,55, 110,55},
 {245,  94,53, 114,52, 122,54, 129,64, 129,69, 126,71, 124,67, 117,55, 110,55},
 {248,  93,53, 113,52, 121,54, 128,64, 128,69, 125,71, 123,67, 117,55, 110,55},
 {252,  92,51, 109,50, 118,52, 124,62, 125,67, 122,70, 120,67, 115,53, 110,53},
 {255,  90,50, 108,49, 116,51, 122,62, 123,67, 121,70, 117,66, 113,53, 107,52},
 {259,  86,46, 103,46, 110,48, 118,61, 119,68, 116,72, 113,68, 107,51, 101,50},
 {262,  85,46, 102,46, 108,48, 117,62, 118,68, 115,71, 112,68, 105,51, 100,50},
 {265,  84,45,  99,45, 106,47, 115,61, 117,66, 114,69, 112,67, 102,50,  98,49},
 {268,  82,44,  94,44, 101,46, 111,59, 114,64, 112,67, 110,65,  96,49,  93,48},
 {271,  81,44,  92,44,  98,46, 109,59, 111,62, 109,65, 107,63,  94,49,  92,48},
 {273,  79,43,  90,43,  96,45, 106,57, 109,61, 107,64, 105,63,  91,48,  89,47},
 {277,  89,53, 111,59, 122,63, 130,76, 132,83, 130,86, 125,83, 118,67, 112,64},
 {281,  90,52, 112,58, 123,62, 130,74, 131,81, 129,84, 124,82, 119,66, 112,63},
 {288,  91,53, 114,58, 125,63, 129,72, 129,78, 127,81, 123,80, 121,66, 116,64},
 {291,  92,53, 115,59, 126,64, 128,70, 128,76, 126,79, 124,78, 122,66, 116,64}
}
for _,p in ipairs(poses) do
  local n,x,y,k,l,a,b,c,d,e,f,g,h,i,j,r,s,u,v=table.unpack(p)
  local col=n>273 and cave or fire
  local dx,dy=rnd((x+k)*.5),rnd((y+l)*.5)
  local low=n>=277
  local lit=(n>=259 and n<=273)
  canvas(n,"Grip • far knuckle and finger")
  -- occlusion shadow on rock
  shape(col[1],{i-1,j,c+1,d+1,e+1,f,g+2,h+1,g-1,h+1,i-1,j+2})
  shape(col[3],{x,y,k,l,a-2,b-1,a,b,c,d,e,f-1,e-1,f+1,g,h,i,j,r,s,u,v})
  shape(col[4],{x,y,k,l,a-1,b-1,c,d,e-1,f,g,h-2,i,j-3,r,s,u,v})
  shape(col[5],{x,y,k,l,a-1,b-1,c,d,e-1,f-2,g-1,h-5,r,s-2,u,v})
  shape(col[6],{x,y,k,l,a-2,b-1,c-1,d-1,a-4,b+1,r,s-2,u,v-1})
  path(col[7],{dx,dy,k,l,a-3,b-1,a,b+1,c-1,d-2})
  ln(k-3,l,k+1,l,col[8])
  path(col[6],{i+1,j-3,e-2,f-2,e-2,f})
  path(col[2],{g-1,h,i,j,i,j-2})
  path(col[4],{i-2,j-4,r,s-1,u,v-1})
  ln(i-1,j-4,rnd(.5*(r+i-1)),rnd(.5*(j+s-4)),col[3])
  path(col[6],{u,v,r-1,s})
  if lit then
    ln(a,b+1,c-2,d-2,col[7])
    path(col[7],{c-1,d,c+1,d+2,e-1,f})
    ln(e-2,f-2,e-1,f-1,col[8])
  end
  if low then
    path(col[6],{dx,dy,k,l,a-2,b-1})
    ln(k,l,k+3,l+1,col[7])
    path(col[5],{x,y,u,v-1,r-2,s-2})
    ln(i+1,j-1,e-1,f,col[4])
  end
end

-- Keep the weight on her toes as the dust travels out and to the left.
-- The nearer cuff catches the rim light a beat after the toe lands.
for k,n in ipairs({16,19,20}) do
  canvas(n,"Landing • shoes under the dust")
  local tones=({
    "442626 644030 88543b 98664c ad7d5b bb9171 c8a487",
    "382124 53352b 734b3b 93674f ad8467 c19c80 d1b498",
    "2b1b1c 47302b 67473b 906e5e a98672 bf9d86 d4b79d"
  })[k]
  local a,b,c,d,e,f,g=palette(tones)
  local ink={a=a,b=b,c=c,d=d,e=e,f=f,g=g}
  stamp(106,122,{
   "......de.......",
   ".....dfedcb....",
   "....ceffeddddcb",
   "...deedfeeeeedb",
   "..efffeeeeeeddb",
   ".fgffffeddddcdb",
   "efffeedcbbbbcbb",
   "ceeeedddccbbba.",
   ".cddddccbbaaa..",
   "..bbcbbbaa....."
  },ink)
  stamp(122,122,{
   "......e.......",
   ".....dedcb....",
   ".....egfeddcb.",
   "....deeefeddcb",
   "....effdeedecb",
   "...deeffefeecb",
   "..efffffeeedbc",
   ".efgggfededdb.",
   ".fgfffeeddedb.",
   ".deeeedddccb..",
   ".cdeeeedcbb...",
   "..bbcccbba....",
   "...aaaaaa....."
  },ink)
  -- Connect the outer cuff to the heel and turn the laces into shadow.
  local cuff,shade=palette("1c293e 172135")
  shape(cuff,{125,120,129,120,131,122,131,123,129,122,127,122,125,121})
  path(shade,{125,122,127,122,129,122,131,123})
  ln(128,123,130,123,d)
  ln(129,124,131,124,e)
  if k==1 then
    -- Partly obscure both heels, and break up the forward toe.
    stamp(105,125,{"...c..","..de..",".ced..","edc..d","cdcdee","bcdeedc","..cddcce","....dc"},ink)
    stamp(132,125,{"..e","dec","cede",".cd","dcc","ced","ecd","dc"},ink)
    ln(128,120,129,119,hex(0x172740))
    pt(116,129,e)
  elseif k==2 then
    stamp(105,127,{"..d.","cdec","dedd","bcded.","...dec"},ink)
    stamp(132,125,{"...","cd","de","ede",".cd","c"},ink)
    box(126,117,130,120,hex(0x182841))
    box(126,117,128,118,hex(0x1e2c43))
  end
end
