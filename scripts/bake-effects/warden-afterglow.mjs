// Store light at the pixels the blade has crossed. Each channel cools at its own
// rate so cyan edges, violet folds and warm contacts keep their identity.
export function afterglow(gain = .78, onBlade = 1) {
  let residual;
  const radius = 4;
  const kernel = [];
  for (let y = -radius; y <= radius; y++) {
    for (let x = -radius; x <= radius; x++) {
      const distance = Math.hypot(x,y);
      if (distance < radius) kernel.push([x,y,(1-distance/radius)**2]);
    }
  }
  return (frame, key) => {
    residual ??= new Float32Array(frame.color.length*3);
    for (let i=0; i<residual.length; i+=3) {
      const fade = key >= 10 ? .39 : .70;
      residual[i] *= fade*.91;
      residual[i+1] *= fade*.98;
      residual[i+2] *= fade;
    }
    for (let i=0; i<frame.color.length; i++) {
      const color=frame.color[i], alpha=(color>>>24)/255;
      if (!alpha) continue;
      const x=i%frame.w, y=Math.floor(i/frame.w);
      for (const [dx,dy,weight] of kernel) {
        const px=x+dx, py=y+dy;
        if(px<0 || py<0 || px>=frame.w || py>=frame.h) continue;
        const base=3*(py*frame.w+px), energy=gain*alpha*weight;
        for(let c=0;c<3;c++){
          const deposit=((color>>>(8*c))&255)*energy;
          residual[base+c]=Math.max(residual[base+c],deposit);
        }
      }
    }
    for(let i=0;i<frame.light.length;i++){
      const light=frame.light[i];
      const exposure=frame.color[i] ? onBlade : 1;
      let combined=0;
      for(let c=0;c<3;c++){
        const value=((light>>>(8*c))&255)+residual[3*i+c]*exposure;
        combined |= Math.min(255,Math.floor(value))<<(8*c);
      }
      frame.light[i]=combined;
    }
  };
}
