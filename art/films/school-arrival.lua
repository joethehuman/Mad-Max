-- Reverse angle between Eleven's two looks. The dance has the winter
-- garland, narrow glazing and transom from the gym and the West Wing.
-- Native ink steps in the door glass and light pool move as one.
glyph=dofile(app.params.root.."/build/glyphs.lua")
local black,night,wall,brick,mortar,panel,blue,edge,bright,metal,spot=
  palette("0b0e1c 131627 25283b 2c3045 1c2033 23293d 303b50 445266 62788b 94a2ae c7d6d5")
local plum,burgundy,berry,pink,peach,paper,light=palette("271b2a 522332 863344 b86a69 d79170 f6c693 fce5b8")
-- Use distinct pigments from the upper hall, with the left edge of the
-- lockers in near-silhouette. The floor converges on the gym threshold.
local function hallway()
  box(0,0,159,143,mortar)
  for y=-5,111,7 do
    local o=(y+5)%14==0 and -10 or 0
    for x=o,158,20 do
      local c=(y>56 or x<16 or x>130) and wall or brick
      box(x,y,x+18,y+5,c)
    end
  end
  box(0,63,159,109,blue);box(0,64,159,66,night)
  box(0,67,159,68,edge);box(0,69,159,70,mortar)
  for _,x in ipairs({7,30,129,152}) do ln(x,71,x,109,panel);ln(x+1,71,x+1,109,edge) end
  box(0,106,159,112,night);ln(0,107,159,107,panel)
  for _,x in ipairs({0,142}) do
    box(x,14,x+17,114,black)
    box(x+1,16,x+16,110,night)
    box(x+1,16,x+16,17,blue)
    ln(x+15,17,x+15,110,wall)
    ln(x+2,19,x+2,107,mortar)
    for y=23,33,3 do
      ln(x+4,y,x+12,y,black);ln(x+4,y+1,x+12,y+1,wall)
    end
    for y=96,101,3 do ln(x+4,y,x+12,y,black) end
    box(x+3,57,x+6,66,black);ln(x+5,61,x+5,64,blue);pt(x+5,58,edge)
    box(x,110,x+17,114,black)
  end
  box(0,114,159,143,night)
  for _,y in ipairs({115,121,131}) do
    ln(0,y,159,y,black);ln(0,y+1,159,y+1,mortar)
  end
  for _,x in ipairs({8,24,40,56,72,87,103,119,135,151}) do
    ln(x,113,x+(x-80),143,black)
  end
  -- Jamb and recessed double doors, shown closed from the hall.
  box(33,19,126,112,black);box(34,20,125,111,edge)
  box(36,22,123,112,night);box(37,24,122,112,black)
  ln(35,22,35,111,blue);ln(124,21,124,111,metal)
  for _,x in ipairs({38,81}) do
    box(x,26,x+40,110,panel)
    box(x+1,27,x+39,106,blue)
    box(x+1,27,x+39,30,panel)
    box(x+2,78,x+38,105,wall)
    ln(x+1,30,x+1,106,edge)
    box(x+3,100,x+37,105,panel);ln(x+3,100,x+37,100,edge)
    for _,s in ipairs({x+5,x+35}) do pt(s,102,night) end
    box(x+2,69,x+38,76,night)
    box(x+3,69,x+37,73,black)
    box(x+4,70,x+36,72,edge);ln(x+4,70,x+36,70,metal)
    ln(x+4,73,x+12,73,panel)
    ln(x+6,70,x+13,70,spot);ln(x+8,71,x+12,71,bright)
    pt(x+5,72,night);pt(x+35,72,night)
    for _,u in ipairs({x+2,x+32}) do
      box(u,28,u+6,30,night);ln(u+1,28,u+5,28,edge)
    end
  end
  for _,x in ipairs({37,120}) do
    for _,y in ipairs({33,67,92}) do
      box(x,y,x+2,y+5,night);ln(x+1,y+1,x+1,y+4,bright)
    end
  end
  ln(31,113,128,113,mortar)
end

local function star(x,y,c)
  stamp(x-4,y-4,{"....+....",".+..+..+.","..+.+.+..","...+++...","+++++++++",
    "...+++...","..+.+.+..",".+..+..+.","....+...."},{["+"]=c})
end
local function decorations()
  -- The sign is a painted board with a narrow gold keyline.
  box(29,4,130,23,black);box(30,5,129,21,burgundy)
  box(31,6,128,20,peach);box(32,7,127,19,plum)
  ln(31,6,128,6,paper);ln(31,20,128,20,berry)
  ln(37,0,37,3,black);ln(122,0,122,3,black)
  ln(38,0,38,3,edge);ln(121,0,121,3,edge)
  star(41,13,peach);star(118,13,peach)
  txt(54,11,"SNOW BALL",burgundy);txt(53,10,"SNOW BALL",light)
  for _,x in ipairs({33,126}) do pt(x,8,berry);pt(x,18,berry) end
  -- A scalloped string of amber bulbs, left/right in the same rhythm.
  for side=0,1 do
    local function mx(x) return side==0 and x or 159-x end
    for x=0,33 do
      local y=11+rnd(.036*x*(33-x)+x*.29)
      pt(mx(x),y,black)
      if x%6==1 then
        pt(mx(x),y+1,black)
        box(mx(x)-1,y+2,mx(x)+1,y+4,burgundy)
        ln(mx(x),y+2,mx(x),y+3,paper);pt(mx(x)-1,y+3,peach)
      end
    end
    local x=mx(22)
    ln(x,26,x,40,night);star(x,44,edge);pt(x,44,metal)
  end
end
local embers={
  {palette("2e1a2a 451f30 5f2634 863344 b45145 c07154")},
  {palette("37192c 692035 872638 a03739 db573e f38a54")},
  {palette("4b1c30 8b2333 b23236 da4431 f58144 fcc16c")},
  {palette("622331 a02c34 cf3632 ed6136 f99a57 ffdfa2")},
  {palette("782636 b53635 e35136 ff8042 ffb467 ffebba")}
}
local function inside(c,level)
  for side=0,1 do
    local x=side==0 and 54 or 90
    box(x-2,33,x+17,64,night);box(x-1,34,x+16,63,edge)
    box(x,35,x+15,62,black);ln(x,63,x+15,63,bright)
    box(x+1,36,x+14,61,c[2])
    box(x+2,43,x+13,59,c[3]);box(x+3,49,x+12,60,c[4])
    box(x+4,55,x+11,61,c[5]);box(x+6,58,x+10,61,c[6])
    -- A string light glimpsed high through the wired glass.
    for j=1,14 do
      local y=38+rnd(math.sin(j*.21)*2)
      pt(x+j,y,c[1])
      if (j+2*side)%5==1 then
        pt(x+j,y+1,c[5]);pt(x+j,y+2,c[6])
      end
    end
    ln(x+2,45,x+4,43,pink);ln(x+2,48,x+8,42,c[5])
    -- The shadow of the roots crosses both panes at different heights.
    if side==0 then
      shape(plum,{x+1,48,x+5,51,x+7,54,x+13,56,x+14,59,x+9,57,x+5,56,x+4,53,x+1,52})
      path(burgundy,{x+5,55,x+5,58,x+3,61})
    else
      shape(plum,{x+14,42,x+10,46,x+8,51,x+5,52,x+2,56,x+8,54,x+10,51,x+12,47,x+14,46})
      path(burgundy,{x+7,53,x+10,56,x+10,58,x+14,61})
    end
    ln(x+2,64,x+13,64,c[1]);ln(x+3,70,x+11,70,c[5])
    -- Streaks reflected on successive floor tiles, broken by grout.
    for y=116,143 do
      if y~=121 and y~=131 then
        local d=(y-116)//7
        local u=x+7+(side==0 and -1 or 1)*d*2
        local w=5+d+level//2
        ln(u-w,y,u+w,y,c[1]);ln(u-w+2,y,u+w-2,y,c[2])
        if y<130 then ln(u-w+4,y,u+w-4,y,c[3]) end
        if y%5==1 then ln(u-2,y,u+1+d,y,c[3]) end
      end
    end
  end
  ln(79,26,79,112,c[1]);ln(80,27,80,110,c[2])
  ln(80,94-level*9,80,111,c[4]);ln(80,109-level*4,80,111,c[6])
  ln(38,111,121,111,c[4]);ln(40,112,119,112,c[6])
  for y=113,120 do
    local a=39-(y-112)
    if y<=116 then
      ln(a,y,159-a,y,c[1]);ln(a+5,y,154-a,y,c[2])
      if y<116 then ln(47,y,112,y,c[4]) end
    else
      ln(a+8,y,152-a,y,c[1])
      for _,u in ipairs({59,101}) do
        ln(u-7,y,u+7,y,c[2]);ln(u-4,y,u+4,y,c[3])
      end
    end
    ln(65+(y-113),y,95-(y-113),y,c[3])
    ln(77,y,82,y,c[5])
  end
  ln(49,114,69,114,c[5]);ln(88,114,109,114,c[5])
  for y=122,142 do
    if y~=131 then
      local w=2+(142-y)//4
      ln(80-w,y,80+w,y,c[1]);ln(79,y,81,y,c[2])
    end
  end
end
-- Varnished metal picks up very little of the lamp colour, except on
-- the edges that face the windows. Cool, stepped shadow on either side.
local pc=app.pixelColor
local function reflected(base,level)
  for y=0,143 do for x=0,159 do
    local c=base:getPixel(x,y)
    local t=math.abs(x-79.5)
    local d=math.max(0,math.floor((t-25)/10)) + (y<24 and math.max(0,math.floor((20-y)/6)) or 0)
    local light=0
    if y<=110 and t<=43 then
      local a=math.abs(t-18)
      local window=math.max(0,6-math.floor(math.sqrt((a/2.5)^2+((y-55)/4)^2)))
      local seam=math.max(0,6-math.floor(t/1.6))
      local foot=math.max(0,7-math.floor((111-y)*.6))
      light=math.max(0,math.floor((level+2)*math.max(window,seam*math.min(1,y/85),foot)/7))
    end
    if y>112 then
      light=math.max(0,math.floor((level+1)*(1-math.max(0,t-25)/36)*(1-(y-112)/38)))
      if t>=61 then light=0 end
    end
    local function adj(v,f) return math.max(4,math.min(252,v-rnd(d*v*.087)+rnd(light*f))) end
    if light~=0 or d~=0 then
      pt(x,y,pc.rgba(adj(pc.rgbaR(c),8),adj(pc.rgbaG(c),1),adj(pc.rgbaB(c),.5),255))
    end
  end end
end
for _,pose in ipairs({{46,1},{48,2},{51,3},{55,5},{56,4},{59,3},{62,2},{66,1}}) do
  local n,level=table.unpack(pose)
  canvas(n,"West Wing • threshold");hallway()
  local back=img
  canvas(n,"West Wing • reflected light");reflected(back,level)
  canvas(n,"West Wing • sign and string lights");decorations()
  canvas(n,"West Wing • light beneath the doors");inside(embers[level],level)
end

-- Restore the full door jamb and jeans as Eleven leaves the foreground.
-- The source's two stationary bottom lines cross her wrist on the turn.
for n=0,97 do
  if n<46 or n>=67 then
    local base=canvas(n,"Hall • lower edge")
    for x=0,159 do
      pt(x,142,base:getPixel(x,141))
      pt(x,143,base:getPixel(x,141))
    end
  end
end
