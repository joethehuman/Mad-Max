-- Quiet contact, both sides of the hug. The opening and final close-up
-- stay exactly as painted. Work only on the two hands as they move.
local light,peach,cream,rust,shadow,warm=palette("d88152 cf7948 df8d56 9f5430 68351f b8683d")
local skin={p=peach,h=light,l=cream,r=rust,d=shadow,b=warm}
for _,p in ipairs({{99,40,58},{103,37,57},{106,33,56},{109,28,56},{112,21,56}}) do
  local n,x,y=table.unpack(p)
  canvas(n,"Max • fingers close around the collar")
  stamp(x,y,{
   "........bppplllllp.",".......bplllllllppp",".....bplllppppppppp",
   "....bplppppppppppll","..bplpprbbppppppppl",".blppbrbpplpppppppp",
   "bpbrdbppllppppppppp","rbrbplhpprbbppppppp","..bplprdbpplppppppp",
   ".bpbrdbpplpprrbbppp",".brdbphpprrbppppbbb","...brbrddbplppppbb.",
   "...rrrd.bplpbbr....",".......bppbr.......","........rr........."
  },skin)
end

local ox,deep,dark,sienna,side,sun,glow=palette("281516 3a1d1a 492017 572419 622c1b 74371f 894425")
local coat={o=ox,d=deep,b=dark,w=sienna,s=side,m=sun,h=glow}
for _,p in ipairs({{123,114,140},{126,114,140},{128,122,133},{132,126,124},
                   {135,128,117},{138,128,109},{141,128,108},{143,128,105},
                   {146,128,103},{148,127,101},{150,126,99},{152,125,97}}) do
  local n,x,y=table.unpack(p)
  canvas(n,"Lucas • thumb and knuckles")
  -- The thumb comes around above the cuff. The fingertips turn behind
  -- Max, progressively lost in the shadow of her hair.
  local out={
    "....dssssb.......","..bwsmhhms.......",".bwsmssbbdd......",
    ".wsmswbbdssssb...",".sswwwwsmhmmssb..","..swwwsswwwwwswd.",
    "...wwswwwwwwwwbd.","....wwwwssssswwd.",".....wwwwwwwwsbd.",
    "......wwwwwwwwbo.",".......bwwwwssbd.",".......bwwwwwwdo.",
    "........bbwwwbd..","........bbbbbdo..","........dbbbbd...",
    "........dwbbo...."
  }
  if n>=138 then
    out[1]="....dwwwwb.......";out[2]="..bbssswwb......."
    out[3]=".bwwswwbbdbbb....";out[4]=".wwswwbbdswwwb..."
    out[5]="..wwwwwssmswswb.."
  end
  if n>=141 then
    for j,row in ipairs(out) do
      out[j]=string.rep(".",math.min(17,math.max(0,j-2)))..row:sub(math.max(1,j-1))
    end
  end
  if n>=146 then
    for j,row in ipairs(out) do out[j]=row:gsub("s","w"):gsub("[hm]","s") end
  end
  stamp(x,y,out,coat)
end
