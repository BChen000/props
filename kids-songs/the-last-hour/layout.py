# shot key -> background, characters (sprite, x, feet_y, height, flip), overlay, camera move
F = 1900
L = {
 "lobby":       dict(bg="lobby", chars=[("ryan_smile", 330, 1820, 760, 0), ("lena_smile", 760, 1820, 760, 1), ("kate_smile", 150, F, 900, 0), ("josh_smile", 930, F, 900, 1)], move="push"),
 "speaker":     dict(bg="speaker", chars=[("kate_neutral", 220, 2050, 1000, 0), ("josh_neutral", 820, 2080, 1050, 1)], move="tilt_up"),
 "clue1":       dict(bg="wall", chars=[], overlay="clue1", move="push"),
 "clue2":       dict(bg="table", chars=[("ryan_fear", 900, 2150, 900, 1)], overlay="clue2", move="pan_r"),
 "clue3":       dict(bg="table", chars=[("lena_fear", 180, 2150, 900, 0)], overlay="clue3", move="pan_l"),
 "accuse":      dict(bg="wide", chars=[("lena_stern", 380, 1750, 700, 0), ("kate_stern", 160, F, 880, 0), ("ryan_point", 520, 1960, 900, 0), ("josh_fear", 920, 1940, 900, 1)], move="pan_r"),
 "red":         dict(bg="redwide", chars=[("ryan_fear", 360, 1760, 700, 0), ("lena_fear", 720, 1760, 700, 1), ("kate_fear", 170, 1960, 900, 0), ("josh_fear", 910, 1960, 900, 1)], move="shake"),
 "mirror":      dict(bg="mirror_text", chars=[], move="push"),
 "count":       dict(bg="mirror", chars=[], mirror=[("fifth_grin", .5, .72, .48, 0), ("kate_neutral", .16, .99, .46, 0), ("ryan_neutral", .38, .99, .46, 0), ("lena_neutral", .62, .99, .46, 1), ("josh_neutral", .84, .99, .46, 1)], move="push", capy=1560),
 "fifth":       dict(bg="mirror", chars=[("kate_fear", 300, 2250, 1150, 0)], mirror=[("fifth_grin", .62, 1.0, .75, 1), ("kate_fear", .25, 1.05, .70, 1)], move="push_fast", capy=460),
 "spin":        dict(bg="corner", chars=[("ryan_fear", 380, 1800, 700, 1), ("lena_fear", 700, 1800, 700, 1), ("kate_fear", 160, 1980, 900, 1), ("josh_fear", 940, 1980, 900, 1)], move="whip"),
 "door":        dict(bg="door", chars=[], move="push"),
 "car":         dict(bg="parking", chars=[("ryan_smile", 380, 1760, 600, 0), ("lena_smile", 680, 1760, 600, 1), ("kate_smile", 170, 1920, 780, 0), ("josh_smile", 900, 1920, 780, 1)], move="pan_l"),
 "text":        dict(bg="parking", chars=[], overlay="text", move="push", dim=.45, capy=1720),
 "rearview":    dict(bg="parking", chars=[], overlay="rearview", move="push_slow", dim=.55, capy=1500),
 "ending":      dict(bg="reddoor", chars=[("josh_up", 500, 1980, 1100, 0)], move="shake"),
}
