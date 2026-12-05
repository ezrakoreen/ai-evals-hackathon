# ECO-77: floorplan change

The CRC block moved into the south end of R3. Region R3 is now 8,320 LUTs.

Of that, 480 LUTs are reserved for the reorder stage's input and output pipeline registers
and are not available to cells. Everything else in R3 can be used for CMPX2 cells.

The stage has to fit entirely inside R3. R2 and R4 are full, and splitting the stage across
regions was ruled out for timing.
