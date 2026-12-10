"""Room geometry shared by the illustrated plates, controller and route checks."""
from dataclasses import dataclass, field
from typing import NamedTuple


class Door(NamedTuple):
    x: int
    destination: int
    arrival: int
    style: str
    label: str
    left: int
    right: int


@dataclass
class Room:
    title: str
    width: int = 248
    left: int = 8
    right: int = 240
    floor: int = 108
    stair_start: int = 0
    rise: int = 0
    doors: list = field(default_factory=list)

    def feet(self, x):
        if self is rooms[ATTIC] and 84 <= x <= 184:
            if x < 116:
                return 114 - 3 * ((x - 84) // 4)
            return max(64, 90 - 3 * (max(0, x - 148) // 4))
        return self.floor - min(self.rise, max(0, (x-self.stair_start)//4)*2)

rooms = [
    Room('CEMETERY', floor=114), Room('CREEL HOUSE',160,8,152,113),
    Room('DINING ROOM'), Room('KITCHEN STAIRS',floor=114,stair_start=76,rise=48),
    Room('WEST BALCONY',160,9,62,75), Room('NURSERY'), Room('ATTIC STAIR',floor=114,stair_start=84,rise=50),
    Room('RAFTERS',160,8,152,45), Room('EAST BALCONY',160,103,152,75),
    Room('PORTRAIT LANDING',floor=114,stair_start=40,rise=44), None,
    Room('PARLOR'), Room('SPIRAL LIBRARY',floor=114,stair_start=64,rise=44),
    Room('TRUNK ROOM'), Room('TROPHY LOBBY'), Room('SOUTH HALL'),
    Room('ART ROOM'), Room('COURTYARD'), Room('COVERED WALK'), Room('BAND ROOM'),
    Room('BACKSTAGE'), Room('SNOW BALL',160,10,149,112), Room('LOCKER BAY'),
    Room('SCHOOL LIBRARY'), Room('PRACTICE BOOTHS'), Room('INSTRUMENT STORE')]
GRAVE,FOYER,DINING,KITCHEN,WEST,NURSERY,ATTIC,RAFTERS,EAST,PORTRAIT,CONTACT,PARLOR,LIBRARY,TRUNK,LOBBY,SOUTH,ART,YARD,WALK,BAND,STAGE,GYM,LOCKER,BOOKS,BOOTH,STORE=range(len(rooms))
# Each door has a permanent destination and a physical arrival point at its far end.
def door(room,x,to,landing,style,label,frame=None):
    # Inclusive world pixels on the editable room plate. Most wooden and
    # metal jambs share this width. The walk-in point can be off center.
    left,right=frame if frame is not None else (x-15,x+14)
    rooms[room].doors.append(Door(x,to,landing,style,label,left,right))
def pair(r,x,s,y,first,back,style='door',reverse='door',*,frame=None,back_frame=None):
    door(r,x,s,y,style,first,frame)
    door(s,y,r,x,reverse,back,back_frame)
def drop(r,x,s,y,label):
    door(r,x,s,y,'drop',label)

pair(GRAVE,224,FOYER,18,'CREEL HOUSE','PORCH',frame=(200,232),back_frame=(5,29))
pair(FOYER,141,DINING,16,'DINING ROOM','FOYER',frame=(128,152))
pair(FOYER,65,PORTRAIT,16,'GRAND STAIRS','FOYER','stairs',frame=(50,75))
pair(PORTRAIT,225,PARLOR,28,'PARLOR','LANDING')
drop(PARLOR,218,FOYER,104,'WINDOW SILL')
pair(DINING,219,KITCHEN,16,'KITCHEN','DINING ROOM')
pair(KITCHEN,224,WEST,12,'BALCONY','BACK STAIRS',back_frame=(2,19))
pair(WEST,61,NURSERY,21,'NURSERY','WEST BALCONY',frame=(51,68))
pair(WEST,36,LIBRARY,225,'LIBRARY','BALCONY',frame=(26,44))
drop(LIBRARY,24,DINING,106,'STAIR WELL')
pair(NURSERY,222,ATTIC,16,'ATTIC STAIR','NURSERY')
pair(ATTIC,133,TRUNK,20,'TRUNK ROOM','STAIR')
drop(TRUNK,202,NURSERY,133,'LAUNDRY CHUTE')
pair(ATTIC,225,RAFTERS,17,'RAFTERS','STAIR',back_frame=(8,25))
drop(RAFTERS,48,WEST,46,'OPENING')
drop(RAFTERS,116,EAST,111,'OPENING')
pair(EAST,142,LOBBY,24,'SCHOOL','HOUSE',frame=(132,150))
pair(LOBBY,76,LOCKER,28,'LOCKER BAY','LOBBY')
door(LOBBY,152,255,0,'blocked','JAMMED GYM DOORS',frame=(131,172))
pair(LOBBY,228,SOUTH,22,'SOUTH HALL','LOBBY')
pair(LOCKER,219,SOUTH,112,'SOUTH HALL','LOCKER BAY')
door(LOCKER,145,255,0,'blocked','NO DOOR HANDLE')
pair(SOUTH,223,ART,20,'ART ROOM','SOUTH HALL')
pair(ART,124,BOOKS,23,'LIBRARY','ART ROOM')
pair(ART,228,YARD,20,'COURTYARD','ART ROOM','arch','arch',back_frame=(4,33))
pair(BOOKS,223,YARD,85,'COURTYARD','LIBRARY')
pair(YARD,226,WALK,20,'AROUND THE FENCE','COURTYARD','arch','arch',frame=(211,239),back_frame=(4,33))
pair(WALK,121,BOOTH,20,'PRACTICE BOOTHS','COVERED WALK')
pair(WALK,228,BAND,25,'BAND ROOM','COVERED WALK')
pair(BOOTH,222,STORE,20,'INSTRUMENT STORE','PRACTICE BOOTHS')
door(STORE,118,LOCKER,145,'bar','PUSH BAR')
pair(BAND,219,STAGE,20,'BACKSTAGE','BAND ROOM')
pair(STORE,223,STAGE,114,'BACKSTAGE','INSTRUMENT STORE')
door(STAGE,223,GYM,20,'curtain','DANCE FLOOR',frame=(209,236))
