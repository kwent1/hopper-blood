#[path="zoom_logic_generated.rs"] mod generated;
const MIN: f32=1.25;
const MAX: f32=10.0;
const STEP: f32=1.25;
fn main() {
 for i in 0..100_003u64 {
  let level=(i*37%4096) as f32/64.0-20.0;
  let factor=level.clamp(MIN,MAX);
  let steps=(i*17%1024) as i64 as f32/8.0-64.0;
  let zoom=(factor*STEP.powf(steps)).clamp(MIN,MAX);
  let sensitivity=i%2==0;
  let turn=if sensitivity {1.0/zoom}else{1.0};
  let test=[generated::starting_zoom(level),generated::wheel_zoom(factor,steps),generated::turn(zoom,sensitivity)];
  let reference=[factor,zoom,turn];
  assert_eq!(test.map(f32::to_bits),reference.map(f32::to_bits));
  println!("{}\t{}\t{}\t{}",i,test[0].to_bits(),test[1].to_bits(),test[2].to_bits());
 }
}
