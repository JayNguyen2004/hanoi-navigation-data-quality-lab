[out:xml][timeout:180];
rel(19331654)->.ward;
way(21.0028,105.8362,21.0251,105.8711)["highway"]->.roads;
rel(bw.roads)["type"~"^restriction(:|$)"]->.turns;
(.ward;.roads;.turns;);
(._;>>;);
out body;
