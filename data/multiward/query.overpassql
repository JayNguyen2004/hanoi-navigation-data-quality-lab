[out:xml][timeout:180];
rel(id:19331657,19335053)->.wards;
.wards map_to_area->.a;
way(area.a)["highway"]->.roads;
rel(bw.roads)["type"~"^restriction(:|$)"]->.turns;
(.wards;.roads;.turns;);
(._;>>;);
out body;
