const unit=value=>Number.isFinite(value)?Math.min(1,Math.max(0,value)):0;

// Preview affect is independent of the recorded grammatical channels. This is
// an avatar presentation layer, not sentiment analysis or a new ISL translation.
export function facialMorphs(values={}, {mood='auto',intensity=1,blink=true}={}, time=0) {
  const strength=unit(intensity);
  const tones={neutral:[0,0,0],happy:[.8,0,.28],sad:[0,.65,0],concerned:[0,.3,0]};
  const tone=tones[mood];
  const smile=unit(tone?tone[0]:values.smile)*strength;
  const sorrow=unit(tone?tone[1]:values.frown)*strength;
  const squint=unit(tone?tone[2]:values.eye_squint)*strength;
  const browRaise=unit(values.brow_raise);
  const sad=unit(values.brow_sad), round=unit(values.mouth_round), teeth=unit(values.mouth_teeth);
  const browLower=unit(Math.max(values.brow_lower||0,values.brow_furrow||0));
  const wide=unit(values.eye_wide), open=unit(values.mouth_open);
  const browRoom=1-unit(Math.max(browRaise,browLower,sad)*4);
  const eyeRoom=1-unit(wide*4);
  // Absolute animation time gives identical expressions on pause/backward seek.
  // Suppress cosmetic blinking while an explicit widened-eye cue is active.
  const phase=((Math.max(0,time)-2.85)%4.7+4.7)%4.7;
  const naturalBlink=blink&&phase<.16?Math.sin(Math.PI*phase/.16)**2*eyeRoom:0;
  return {
    Fcl_BRW_Surprised:browRaise,
    Fcl_BRW_Angry:browLower,
    Fcl_BRW_Joy:smile*.25*browRoom,
    Fcl_BRW_Sorrow:Math.max(sad,sorrow*.7*browRoom),
    Fcl_EYE_Surprised:wide,
    Fcl_EYE_Close:Math.max(unit(values.blink),naturalBlink),
    Fcl_EYE_Fun:Math.max(squint,smile*.15)*eyeRoom,
    Fcl_EYE_Sorrow:Math.max(sad*.7,sorrow*.2)*eyeRoom,
    Fcl_MTH_Joy:smile*(1-open),
    Fcl_MTH_Down:Math.max(unit(values.mouth_down),sorrow*(1-open)),
    Fcl_MTH_Fun:unit(values.smile_closed),
    Fcl_MTH_Angry:unit(values.mouth_frown),
    // This face has a very small mouth. Widening it keeps the shape readable at normal size.
    Fcl_MTH_Large:Math.max(unit(values.smile_closed)*.6,unit(values.mouth_frown)*.6,teeth*.7,sad*.4),
    Fcl_MTH_E:teeth,
    Fcl_MTH_U:round,
    Fcl_MTH_A:open,
  };
}
