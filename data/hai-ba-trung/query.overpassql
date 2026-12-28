[out:xml][timeout:90];
rel(19331654)->.ward;
.ward map_to_area->.a;
way(area.a)["highway"]->.roads;
rel(bw.roads)["type"="restriction"]->.turns;
(.ward;.roads;.turns;);
(._;>>;);
out body;
