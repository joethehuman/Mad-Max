-- Editable transparent 24x24 cels. Each eight-line band uses two OBJ tiles.
local root=app.params.root
dofile(root.."/art/draw.lua")
local ink,red,copper,amber=palette("282038 984030 d87840 e4c345")
local colors={i=ink,r=red,c=copper,a=amber}
local function stamp(x,y,rows,mirror)
 for row,line in ipairs(rows) do for col=1,#line do
  local color=colors[line:sub(col,col)]
  if color then pt(x+(mirror and #line-col or col-1),y+row-1,color) end
 end end
end
local open={"i.......","ir......",".ic.....",".irc....",".irrc...","..irrci.","..irirci","...i.irr"}
local fall={"........","........","ii......",".rcci...","iirrrci.","..irrrrc","...iirrr",".....iir"}
local fold={"........","........","........","........","........","....iiii","..iccccr",".iiirrrr"}
local listen={"ii......","iri.....","irci....",".irci...","..irci..","..irrc..","...icrci","....irrc"}
local sprite=Sprite(24,24,ColorMode.RGB)
sprite.layers[1].name="Listener / beat, fold, and cupped ear"
for f=1,5 do
 if f>1 then sprite:newEmptyFrame() end
 local cel=sprite.layers[1]:cel(f) or sprite:newCel(sprite.layers[1],f,Image(24,24,ColorMode.RGB))
 img=cel.image;img:clear()
 stamp(0,0,({open,fall,fold,fall,listen})[f],false)
 stamp(16,0,({open,fold,fold,open,listen})[f],true)
 stamp(4,8,{
  ".irri......ii.ci","..icri..iicciici",".iircciicciiccci","iirrrrcirriiiiic",
  ".iirrcririciiaai","..iiirrrrriccici","....iirririiiii.","....iriirrii...."
 },false)
 -- Copper rims keep the wing tips readable as they pass dark rafters.
 for _,x in ipairs({0,16}) do
  for y=0,7 do
   for col=0,7 do
    local xx=x+(x==0 and col or 7-col)
    local c=img:getPixel(xx,y)
    if c==red or c==copper or c==ink then
     if y%2==0 then pt(xx,y,copper) end
     break
    end
   end
  end
 end
 if f==5 then ln(15,9,19,8,copper);ln(16,12,18,12,amber);pt(19,11,amber) end
 stamp(4,16,{
  "...ir..iri.ii...","..ir...ir...ri..",f==3 and ".ir....ir..ci..." or ".ir...ir.....c..",
  "ir....ir........","c....c.........."
 },false)
 -- The face tile shares Max's ink/copper/gold palette.
 for y=8,15 do for x=12,19 do if img:getPixel(x,y)==red then img:drawPixel(x,y,ink) end end end
 sprite.frames[f].duration=({.105,.075,.125,.085,.18})[f]
end
sprite:saveAs(root.."/art/mind/12 The Listener.aseprite")
