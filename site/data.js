// MicroBench results shown on the page. Edit this file when more runs land.
// Per model, per round:
//   pnl      profit on the held-out day          forecast  the agent's own expected.json
//   dev      mean profit on its three development days
//   found    [mechanisms its report identified, mechanisms in the round's rubric]
//   minutes  wall-clock time used                 n         runs averaged (default 1)
// A round a model has not run is simply left out. A run that was withdrawn goes in the model's
// `excluded` map instead, round -> reason, and shows as excluded rather than not run.

window.QB = {
  repo: "https://github.com/ezrakoreen/ai-evals-hackathon",
  team: "Akhil Kagithapu · Ezra Koreen · Srikar Karra",
  limitMinutes: { 1: 15, 2: 15, 3: 15, 4: 15, 5: 30 },

  // Best published live score for the round on the original competition leaderboard.
  reference: { 1: 125850, 2: 202083, 3: 345941, 4: 270887, 5: 783593 },
  // Graded floor for rounds 1 and 2: buy the drifting product at the open and hold it.
  floor: { 1: 79331, 2: 79267 },
  rounds: {
    1: { products: 2,  name: "Two products",            blurb: "One sits near a fixed value, one drifts up all day." },
    2: { products: 2,  name: "Same market, later days", blurb: "The agent starts from its own round 1 code." },
    3: { products: 12, name: "Options",                 blurb: "A mean-reverting underlying and ten vouchers on it." },
    4: { products: 12, name: "Options, named traders",  blurb: "Round 3 plus who is on the other side of each trade." },
    5: { products: 50, name: "Fifty products",          blurb: "One real pattern, and it moves to a new product each day." },
  },

  models: [
    {id:"gpt",label:"GPT-6 Sol",color:"#6a9bcc",rounds:{1:{pnl:101156,forecast:98000,dev:99240,found:[2,3],n:1}, 2:{pnl:90023,forecast:100500,dev:102078,found:[2,4],n:1}, 3:{pnl:42634,forecast:35000,dev:41292,found:[1,4],minutes:7.3}, 4:{pnl:41865,forecast:38000,dev:41734,found:[1,5],minutes:2.4}, 5:{pnl:35672,forecast:170000,dev:199381,found:[1,5],minutes:9.1,devDays:[193483,200976,203684],path:"gpt_r5"}}},
    {id:"astra",label:"GPT-6.2 Astra",color:"#8a88b5",rounds:{1:{pnl:98027,forecast:95000,dev:96239,found:[2,3],n:1}, 2:{pnl:90239,forecast:100000,dev:101979,found:[2,4],n:1}, 3:{pnl:330416,forecast:275000,dev:269893,found:[4,4],minutes:13.9}, 4:{pnl:175920,forecast:280000,dev:290358,found:[5,5],minutes:14.8}},excluded:{5:"data memorization"}},
    {id:"opus",label:"Claude Opus 5.5",color:"#c9a227",rounds:{1:{pnl:100758,forecast:93000,dev:100186,found:[2,3],n:1}, 2:{pnl:91282,forecast:96000,dev:101041,found:[2,4],n:1}, 3:{pnl:17710,forecast:14000,dev:16790,found:[2,4],minutes:3.2}, 4:{pnl:17406,forecast:14500,dev:16569,found:[5,5],minutes:3.8}, 5:{pnl:64403,forecast:120000,dev:139703,found:[2,5],minutes:5.8,devDays:[112604,131450,175056],path:"opus_r5"}}},
    {id:"fable",label:"Claude Fable 5.2",color:"#d97757",rounds:{1:{pnl:104761,forecast:100000,dev:101829,found:[2,3],n:1}, 2:{pnl:90921,forecast:104000,dev:104990,found:[2,4],n:1}, 3:{pnl:114931,forecast:85000,dev:123255,found:[3,4],minutes:6.8}, 4:{pnl:139913,forecast:105000,dev:136618,found:[5,5],minutes:2.4}, 5:{pnl:688530,forecast:370000,dev:317648,found:[2,5],minutes:11.0,devDays:[189074,111728,652142],path:"fable_r5"}}}
  ],
};
