-- Two 16 x 8 ground shadows, close and airborne, painted on the native grid.
local s=Sprite(32,8,ColorMode.RGB);local img=s.cels[1].image
s.layers[1].name="Wheel contact / airborne"
-- Preserve both 16-pixel runtime cells and their shared board anchor.
local rows={"..####...####...................", "...###....##.........######....."}
for y,row in ipairs(rows) do for x=1,#row do
 if row:sub(x,x)=="#" then img:drawPixel(x-1,y-1,Color{r=56,g=72,b=96}) end
end end
s:saveAs(app.params.root.."/art/Wheel shadow.aseprite")
