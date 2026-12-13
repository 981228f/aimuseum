// The Atlas exhibits are seeded generative illustrations, independent of the articles' evidence.
(() => {
  'use strict';
  const {sin, cos, sqrt, exp, abs, min, max, PI} = Math;
  const tau = 2 * PI;
  const count = 108000;
  const stride = 6;
  const distance = 9;

  // Each particle keeps its identity across exhibits. Normalized coordinates,
  // intensity, radius and temperature travel together during transitions.
  function exhibit(story) {
    const id = story.id || 'dwarf-planet';
    const topic = [id, story.title, story.category].join(' ').toLowerCase();
    let seed = 19;
    for (const char of id) seed = Math.imul(31, seed) + char.charCodeAt(0) | 0;
    const rand = () => ((seed = Math.imul(1664525, seed) + 1013904223 | 0) >>> 0) / 4294967296;
    const noise = () => (rand() + rand() + rand() - 1.5);
    const cloud = new Float32Array(count * stride);
    let next = 0;
    const add = (x, y, z, intensity, size, tint = 0) => {
      cloud[next++] = x;
      cloud[next++] = y;
      cloud[next++] = z;
      cloud[next++] = intensity * (.45 + 1.15 * rand());
      cloud[next++] = size * (.72 + .56 * rand());
      cloud[next++] = tint;
    };

    // A gaseous planet. All rings share the same equatorial plane. Density
    // changes, narrow divisions and a cast shadow break up the reflected light.
    function planet(i) {
      const a = tau * rand();
      const u = cos(a), v = sin(a);
      if (i < 68800) {
        const lat = 2 * rand() - 1;
        const radius = sqrt(1 - lat * lat);
        const x = u * radius, z = v * radius;
        const t = lat + .011 * sin(5*a + 12*lat) * cos(29*lat - 4*a) + .004 * sin(14*a + 6*lat);
        const bands = .85 + .24 * sin(31*t) + .18 * cos(57*t + .83*sin(t*24))
          + .13 * sin(128*t + sin(t*36)) + .08 * cos(380*t);
        const light = 1.21 * bands;
        const r = 1 + noise() * .003;
        add(x*r, lat*r, z*r, light, .99, .03);
      } else if (i < 101600) {
        const broad = rand();
        const r = broad < .49 ? 1.43 + .34*rand() :
          broad < .78 ? 1.82 + .26*rand() :
          broad < .92 ? 1.2 + .23*rand() :
          broad < .97 ? 2.117 + noise()*.008 : 1.8 + noise()*.57;
        const shadow = r * (u * -.49 + v * .36);
        const lit = shadow < 0 && r*r - shadow*shadow < 1 ? .09 : 1;
        const bands = .71 + .21*cos(89*r) + .19*cos(177*r) + .12*sin(342*r);
        const scattered = broad >= .97;
        const size = rand() > .985 ? 1.93 : .92;
        add(r*u, noise()*(scattered ? .17 : .014), r*v, bands*lit*(broad > .78 ? .49 : 1), size, .22);
      } else if (i < 105000) {
        const r = i < 103300 ? 2.32 : 2.16;
        add(r*u, r*v*(i < 103300 ? -.105 : .61), r*v, .24 + .17*v, .69, .6);
      } else {
        const up = i < 107200;
        const y = 2 * rand() - 1;
        const r = (up ? .081 : .043) * sqrt(1 - y*y);
        add((up ? 1.36 : -1.16) + r*u, (up ? .8 : -.79) + (up ? .081 : .043)*y,
          (up ? -.82 : .41) + r*v, max(0, .49*y - .24*u + .21*v), .69, .46);
      }
    }

    // A four-dimensional cube projected through successive rotations in XW and ZW.
    function cube() {
      const axis = Math.floor(rand()*4);
      const p = [];
      for (let j = 0; j < 4; j++) p.push(j === axis ? 2*rand()-1 : rand() > .5 ? 1 : -1);
      const face = rand() < .22;
      if (face) p[(axis+1)%4] = 2*rand()-1;
      const [x,y,z,w] = p;
      const X = .98*x + .20*w, W = .98*w - .20*x;
      const Z = z*.99 + W*.14;
      const scale = 1.90/(3.12 - .99*W + .14*z);
      const dust = rand() < .17;
      const spread = dust ? .18 : .037;
      add(X*scale + noise()*spread, y*scale + noise()*spread, Z*scale + noise()*spread,
        (face ? .18 : dust ? .21 : .62) * (1+.23*w), face ? .94 : .88, w < 0 ? .8 : .05);
    }

    // A curling wave with lines of constant phase and a dispersed crest.
    function ocean() {
      const a = rand()*2 - 1;
      const x = a * 1.95;
      const v = rand();
      const line = Math.floor(v*117);
      const z = (line/117 - .5)*3.24 + noise()*.008;
      const phase = z - .54*sin(1.6*x) - .24*cos(x*2.63 + z*2);
      const crest = exp(-3.7*phase*phase) * (.87 + .22*cos(2.2*x));
      const spray = rand() < crest*.34 ? rand()**3 : 0;
      const y = .16*sin(5*phase+x) + .11*cos(3*x+5*z) + 1.16*crest - .43;
      const edge = min(1, (1 - abs(a))*5, (1-v)*12, v*12);
      add(x + noise()*spray*.36, y + noise()*.017 + spray*.65,
        z + .6*crest + .28*spray, (.21+.67*crest+.18*rand()) * edge, .94, .67-.5*crest);
    }

    function galaxy() {
      const core = rand() < .17;
      const r = core ? abs(noise())*.49 : 2.13*rand()**.71;
      const arm = Math.floor(rand()*4);
      const a = 3.4*Math.log(1.12+r) + arm*PI/2 + noise()*(core ? 8 : .24 + rand()**5);
      const color = .17 + r*.27;
      const light = core ? .36 : (.3 + .21*sin(14*r+arm))*min(1,(2.18-r)*3);
      add(r*cos(a), noise()*(core ? .36 : .11), r*sin(a), light,
        rand() < .016 ? 2.22 : .9, color);
    }

    function helix() {
      const rung = rand() < .32;
      const p = rung ? Math.floor(rand()*33)/32 : rand();
      const a = 4.5*PI*p;
      const r = .55*(rung ? 2*rand()-1 : rand() < .5 ? -1 : 1);
      const spread = (rung ? .036 : .13) + rand()**16*.37;
      const edge = min(1,p*16,(1-p)*16);
      add(3.97*(p-.5) + noise()*spread, r*cos(a) + noise()*spread, r*sin(a) + noise()*spread,
        (.37+.14*cos(64*PI*p))*edge, .92, rung ? .89 : .13);
    }

    // A trefoil and its higher winding-number relatives. Sweep a rippled
    // tube along the curve in its moving normal plane.
    const winding = id === 'two-numbers' || id === 'knot-signature' ? 3 : 3+2*(abs(seed)%3);
    function knot() {
      const a = tau*rand();
      const ca = cos(2*a), sa = sin(2*a), c = cos(winding*a), s = sin(winding*a);
      const r = 1.1+.44*c;
      const b = (Math.floor(rand()*31) + noise()*.09)*tau/31 + a*3;
      const radius = (.235 + .024*cos(7*b)) * (rand() < .12 ? rand()*1.9 : 1);
      const du = radius*cos(b), dv = radius*sin(b) / Math.hypot(2*r,.44*winding);
      const radial = r + du*c - dv*2*r*s, around = -dv*.44*winding;
      const z = .57*s + du*s + dv*2*r*c;
      add(.91*(radial*ca - around*sa), .91*(radial*sa + around*ca),.91*z,
        .36 + .33*z, .92, .4-.33*z);
    }

    const atoms = [];
    const bonds = [];
    function molecule() {
      if (!atoms.length) {
        for (let n = 0; n < 6; n++) {
          const a = tau*n/6;
          atoms.push([.85*cos(a),.85*sin(a),.25*cos(3*a),.24]);
          bonds.push([n,(n+1)%6]);
        }
        for (let n = 0; n < 6; n++) {
          const a = tau*n/6;
          atoms.push([1.56*cos(a),1.56*sin(a),-.48*cos(3*a),.14+(n%3)*.046]);
          bonds.push([n,n+6]);
        }
      }
      const atom = rand() < .72;
      const [start,k] = bonds[Math.floor(rand()*bonds.length)];
      const j = atom ? Math.floor(rand()*atoms.length) : start;
      const [x,y,z,r] = atoms[j];
      const other = atoms[k];
      const t = atom ? 0 : rand();
      const a = tau*rand(), b = 2*rand()-1;
      const radius = (atom ? r : .037)*(rand() < .17 ? .83 + rand()*.96 : 1);
      const ring = radius*sqrt(1-b*b);
      add(x+(other[0]-x)*t+ring*cos(a),y+(other[1]-y)*t+ring*sin(a),
        z+(other[2]-z)*t+radius*b, atom ? .32 + .31*b : .39, .91, atom && j%3 ? .1 : .72);
    }

    function scroll() {
      const a = 7.7*PI*rand();
      const r = .22 + .034*a;
      const y = (rand()-.5)*2.58;
      const line = sin(y*94+.8*sin(a*10));
      add(r*cos(a),y,r*sin(a),.2+.2*cos(a)+.24*line, .84,.05);
    }

    // Build all clouds at the same resolution so a transition never needs
    // index matching, even when a new story interrupts the previous transition.
    let generate = knot;
    let pitch = -.27, yaw = -.15, roll = .46;
    if (/hubble|galaxy|radio-bursts|physics|quantum circuit/.test(topic)) {
      generate = galaxy; pitch = .58; yaw = .36; roll = -.37;
    } else if (/planet|astronomy/.test(topic)) {
      generate = planet; pitch = .31; yaw = 0; roll = .48;
    } else if (/hypercube|cube|grid|computing|robot-lab|metallic-glass|convex/.test(topic)) {
      generate = cube; pitch = -.35; yaw = -.53; roll = .15;
    } else if (/scroll|scribe/.test(topic)) {
      generate = scroll; pitch = -.63; yaw = -.2; roll = -.74;
    } else if (/vedamore|ocean|whale|fleet|quake|geology|nazca|archaeology|elephant/.test(topic)) {
      generate = ocean; pitch = .42; yaw = -.23; roll = .17;
    } else if (/chemistry|molecule|chemical|dendral|halicin/.test(topic)) {
      generate = molecule; pitch = .52; yaw = .22; roll = .31;
    } else if (/biology|rna|dna|gene|yeast|nuclear-pore/.test(topic)) {
      generate = helix; pitch = .17; yaw = -.19; roll = .53;
    }
    for (let i = 0; i < count; i++) generate(i);
    return {cloud, pitch, yaw, roll, planet:Number(generate === planet), zoom:1};
  }

  // One additive point sprite per sample. The software renderer uses the same
  // positions, lighting and subpixel filter on devices that disable WebGL.
  function webgl(gl) {
    const program = gl.createProgram();
    function shader(kind, code) {
      const s = gl.createShader(kind);
      gl.shaderSource(s, code);
      gl.compileShader(s);
      gl.attachShader(program,s);
      gl.deleteShader(s);
    }
    shader(gl.VERTEX_SHADER, `
      attribute vec4 point;
      attribute float cool;
      uniform vec2 viewport;
      varying vec4 color;
      varying vec2 position;
      varying float radius;
      void main() {
        position = point.xy;
        radius = point.w;
        color = vec4(mix(vec3(1.,.978,.927),vec3(.63,.8,1.),cool),1.)*point.z;
        gl_Position = vec4(2.*position/viewport-1.,0.,1.);
        gl_PointSize = ceil(2.*radius+1.);
      }`);
    shader(gl.FRAGMENT_SHADER, `
      precision highp float;
      varying vec4 color;
      varying vec2 position;
      varying float radius;
      void main() {
        vec2 shape = max(vec2(0.),1.-abs(gl_FragCoord.xy-position)/radius);
        gl_FragColor = color*shape.x*shape.y;
      }`);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
    for (const [name, size, offset] of [['point',4,0],['cool',1,16]]) {
      const loc = gl.getAttribLocation(program,name);
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc,size,gl.FLOAT,false,20,offset);
    }
    const viewport = gl.getUniformLocation(program,'viewport');
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    return {
      draw(points,n,w,h) {
        gl.viewport(0,0,w,h);
        gl.uniform2f(viewport,w,h);
        gl.clear(gl.COLOR_BUFFER_BIT);
        gl.bufferData(gl.ARRAY_BUFFER,points.subarray(0,n),gl.STREAM_DRAW);
        gl.drawArrays(gl.POINTS,0,n/5);
      },
      destroy() {
        gl.deleteProgram(program);
        gl.deleteBuffer(buffer);
      }
    };
  }

  function software(ctx) {
    let frame;
    return {
      draw(points,n,w,h) {
        if (!frame || frame.width !== w || frame.height !== h) frame = ctx.createImageData(w,h);
        const pixels = frame.data;
        pixels.fill(0);
        for (let i = 0; i < n; i+=5) {
          const x = points[i]-.5, y = h-points[i+1]-.5;
          const r = points[i+3], b = 255*points[i+2], tint = points[i+4];
          for (let row = max(0, Math.ceil(y-r)); row <= min(h-1,y+r); row++) {
            const line = b*(1-abs(y-row)/r);
            for (let col = max(0, Math.ceil(x-r)); col <= min(w-1,x+r); col++) {
              const j = 4*(col + row*w);
              const value = line*(1-abs(x-col)/r);
              pixels[j+3] += value;
              pixels[j] = 255-94*tint;
              pixels[j+1] = 249-45*tint;
              pixels[j+2] = 236+19*tint;
            }
          }
        }
        ctx.putImageData(frame,0,0);
      },
      destroy() {}
    };
  }

  window.createSculpture = canvas => {
    const gl = canvas.getContext('webgl', {alpha:true, antialias:false, depth:false});
    let renderer = gl ? webgl(gl) : software(canvas.getContext('2d'));
    const media = matchMedia('(prefers-reduced-motion: reduce)');
    const points = new Float32Array(count*5);
    let current, origin, pose, paused = media.matches, destroyed = false;
    let angleX = 0, angleY = 0, vx = 0, vy = 0, magnification = 1;
    let raf = 0, last = 0, time = 0, progress = 1;
    function render() {
      const ratio = min(devicePixelRatio || 1,gl ? 2 : 1.5);
      const w = Math.round(canvas.clientWidth*ratio), h = Math.round(canvas.clientHeight*ratio);
      if (!w || !h || !current) return;
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }
      const t = progress*progress*(3-2*progress);
      const mix = (a,b) => a+(b-a)*t;
      const pitch = mix(origin.pitch,current.pitch) + angleX + .046*sin(.23*time);
      const yaw = mix(origin.yaw,current.yaw) + angleY + .39*sin(.19*time);
      const roll = mix(origin.roll,current.roll);
      const cp = cos(pitch), sp = sin(pitch), cy = cos(yaw), sy = sin(yaw);
      const cr = cos(roll), sr = sin(roll);
      const a = origin.cloud, b = current.cloud;
      const planet = mix(origin.planet,current.planet);
      const zoom = mix(origin.zoom,current.zoom)*magnification;
      pose = {pitch,yaw,roll,planet,zoom,t};
      const scale = min(w/4.75,h/3.47) * zoom;
      const size = (scale/150)**.7 * ratio**.3;
      const density = min(1.65, (scale/150/size)**2);
      let n = 0;
      for (let i = 0; i < b.length; i += stride) {
        const x = mix(a[i],b[i]), y = mix(a[i+1],b[i+1]), z = mix(a[i+2],b[i+2]);
        const u = x*cy + z*sy, v = z*cy - x*sy;
        const Y = y*cp - v*sp, Z = y*sp + v*cp;
        const X = u*cr - Y*sr;
        const depth = distance/(distance-Z);
        let light = mix(a[i+3],b[i+3]), tint = mix(a[i+5],b[i+5]);
        if (planet) {
          if (i < 68800*stride) {
            const daylight = max(0, -.78*X + .44*(u*sr + Y*cr) + .44*Z);
            light *= 1 - planet + planet*(.029 + daylight);
            const rim = exp(-10*abs(Z-1/distance));
            light *= 1 - planet*min(1,max(0,(1/distance-Z)*35));
            light += rim*.19*planet;
            tint += rim*.6*planet;
          } else if (Z < 1/distance && (u*u+Y*Y)*depth*depth < 1.0125) {
            light *= 1-planet;
          }
        }
        if (light < .004) continue;
        const radius = mix(a[i+4],b[i+4])*size*depth;
        const r = max(.94,radius);
        points[n++] = w*.5 + X*scale*depth;
        points[n++] = h*.5 + (u*sr + Y*cr)*scale*depth;
        points[n++] = light*density*(radius/r)**2;
        points[n++] = r;
        points[n++] = tint;
      }
      renderer.draw(points,n,w,h);
    }

    function tick(now) {
      raf = 0;
      if (paused || destroyed || document.hidden) return;
      // During passive viewing 30 frames/s is enough for the slow orbital drift.
      const dt = min(.1,max(0,(now-last)/1000));
      if (progress === 1 && dt < .031 && abs(vx)+abs(vy) < .01) {
        raf = requestAnimationFrame(tick);
        return;
      }
      last = now;
      progress = min(1,progress + dt/.95);
      time += dt;
      angleX += vx*dt; angleY += vy*dt;
      vx *= exp(-6*dt); vy *= exp(-6*dt);
      render();
      raf = requestAnimationFrame(tick);
    }
    function refresh() {
      if (destroyed) return;
      if (paused) { progress = 1; vx = vy = 0; }
      render();
      if (!raf && current && !paused && !document.hidden) {
        last = performance.now();
        raf = requestAnimationFrame(tick);
      }
    }
    function show(story) {
      const next = exhibit(story);
      if (pose && !paused) {
        // Capture the visible state on rapid changes, including an unfinished
        // morph or manual rotation. The previous source can be reused in place.
        let cloud = current.cloud;
        if (pose.t < 1) {
          cloud = origin.cloud;
          for (let i = 0; i < cloud.length; i++) cloud[i] += (current.cloud[i]-cloud[i])*pose.t;
        }
        origin = {...pose,cloud};
        progress = 0;
      } else {
        origin = next;
        progress = 1;
      }
      current = next;
      angleX = angleY = vx = vy = time = 0;
      magnification = 1;
      refresh();
    }
    const observer = new ResizeObserver(refresh);
    observer.observe(canvas);
    const reduce = () => { paused = media.matches; refresh(); };
    media.addEventListener('change',reduce);
    document.addEventListener('visibilitychange',refresh);
    function restore() {
      renderer = webgl(gl);
      refresh();
    }
    function lost(e) { e.preventDefault(); }
    canvas.addEventListener('webglcontextlost',lost);
    canvas.addEventListener('webglcontextrestored',restore);
    return {
      show,
      capture(ctx,x,y,width,height) {
        render();
        ctx.drawImage(canvas,x,y,width,height);
      },
      rotate(dx,dy) {
        const unit = 3/max(canvas.clientWidth,canvas.clientHeight,1);
        angleX += dy*unit; angleY += dx*unit;
        vx = min(3,max(-3,dy*unit*11)); vy = min(3,max(-3,dx*unit*11));
        if (!raf) refresh();
      },
      zoom(factor) {
        magnification = min(2.4,max(.62,magnification*factor));
        if (!raf) refresh();
      },
      pause(value) {
        if (paused === value) return;
        paused = value;
        if (paused) { cancelAnimationFrame(raf); raf = 0; }
        refresh();
      },
      destroy() {
        destroyed = true;
        cancelAnimationFrame(raf);
        observer.disconnect();
        media.removeEventListener('change',reduce);
        document.removeEventListener('visibilitychange',refresh);
        canvas.removeEventListener('webglcontextlost',lost);
        canvas.removeEventListener('webglcontextrestored',restore);
        renderer.destroy();
      }
    };
  };
})();
