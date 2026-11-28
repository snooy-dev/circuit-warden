// A path travels along the slash (u), and may move from its inner to outer edge (v).
// Each style paints its own conducting material into the empty frame.
export function drawCurrent(p, cuts, index, style, c) {
  const tail = index >= 4, phase = index % 2;
  const fade = [1, .86, .66, .31][index-2];
  function point(u, v) {
    const pos = Math.max(0, Math.min(1, u)) * (cuts.length-1);
    const j = Math.floor(pos), next = Math.min(j+1, cuts.length-1), t = pos-j;
    return [0,1].map(axis => {
      const section = k => cuts[k][0][axis]*(1-v) + cuts[k][1][axis]*v;
      return section(j)*(1-t) + section(next)*t;
    });
  }
  function ribbon(from, to, center, breadth, ink, glow=0) {
    let old;
    const steps = Math.max(2, Math.ceil((to-from)*64));
    for (let j=0; j<=steps; j++) {
      const u = from+(to-from)*j/steps, v=center(u);
      const r=breadth(u)*Math.min(1,(j+.1)/3,(steps-j+.1)/3);
      const a=point(u,v-r), b=point(u,v+r), mid=point(u,v);
      if (old) {
        p.poly([old.a,a,b,old.b],c[ink]);
        if (glow) p.glowLine(...old.mid,...mid,5,c[ink],glow*fade);
      }
      old={a,b,mid};
    }
  }
  const steady = v => () => v;
  if (style === 'core' || style === 'split-core') {
    const center = u => .52+.12*Math.sin(5*u+phase*.75);
    ribbon(0,1,center,steady(tail?.20:.39),2,.21);
    if (style === 'split-core') {
      // A continuous luminous field under both lobes keeps their seam full of color.
      const field = tail ? .16 : .33;
      ribbon(.015,.985,center,steady(field),3);
      const wave = (u, mid, half) => Math.max(0, 1-((u-mid)/half)**2)**2;
      const split = u => tail ? 0 : wave(u, phase ? .58 : .47, phase ? .21 : .31);
      const crest = [.47,.64,.69,.83][index-2];
      const reach = tail ? .26 : .40;
      const pulse = u => wave(u, crest, reach);
      for (const ink of [4,5,6]) {
        for (const side of tail ? [0] : [-1,1]) {
          const lobe = u => center(u)+side*field*.68*split(u);
          const breadth = u => field*(.66-.35*split(u))*(1+side*.10);
          if (ink===4) ribbon(.035,.97,lobe,breadth,ink);
          if (ink===5) ribbon(.05,.96,lobe,u=>breadth(u)*(.54+.34*pulse(u)),ink);
          if (ink===6) ribbon(Math.max(.07,crest-reach),Math.min(.94,crest+reach),
                              lobe,u=>breadth(u)*pulse(u)*.82,ink);
        }
      }
      return;
    }
    ribbon(.015,.985,center,steady(tail?.085:.18),4,.15);
    const start = tail ? .12+phase*.19 : phase*.16;
    ribbon(start,Math.min(1,start+.66),center,u=>.095*Math.sin(Math.PI*(u-start)/.66),6,.18);
  } else if (style === 'braid') {
    const lanes = tail ? 2-phase : 3;
    for(let k=0;k<lanes;k++) {
      const path=u=>.5+.32*Math.sin(u*Math.PI*3.4+phase*.85+k*2.094);
      ribbon(0,1,path,steady(k===1?.10:.068),[3,5,2][k],.19);
    }
  } else if (style === 'pulse') {
    const n=tail?3:7;
    for(let k=0;k<n;k++) {
      const a=k/n+phase*.026, b=Math.min(1,a+.91/n);
      if(b<=a || (tail && phase && k!==1)) continue;
      const head=u=>(u-a)/(b-a);
      const path=u=>.38+.19*head(u);
      ribbon(a,b,path,u=>.035+.32*head(u),k===(phase+2)%n?6:3,.19);
      ribbon(a+.46*(b-a),b,path,u=>.09*head(u),5);
    }
  } else if (style === 'fork') {
    const trunk=u=>.46+.13*Math.sin(7*u+phase*.65);
    ribbon(0,1,trunk,steady(.092),5,.25);
    for(let k=0;k<(tail?2:5);k++){
      const a=.05+k*.16+phase*.025, b=a+.19;
      const fork=u=>trunk(u)+(k%2?-.36:.36)*Math.sin(Math.PI*(u-a)/(b-a));
      ribbon(a,b,fork,steady(.053),k%2?3:4,.14);
    }
  } else if (style === 'corona') {
    // Overlapping ionized knots make a continuous, soft edge with a granular core.
    const count=tail?16:49;
    for(let k=0;k<count;k++){
      const u=(k+.5)/count;
      const v=.49+.28*Math.sin(k*2.4+phase*.8);
      const [x,y]=point(u,v), inner=point(u,0), outer=point(u,1);
      const span=Math.hypot(inner[0]-outer[0],inner[1]-outer[1]);
      const r=Math.min(tail?2.4:5.6,.6+span*.2);
      p.glow(x,y,r*2.5,c[3],.7*fade);
      if ((k+phase)%3===0) p.circle(x,y,Math.max(.7,r*.49),c[k%2?4:5]);
    }
  } else throw new Error('Unknown current style: '+style);
}
