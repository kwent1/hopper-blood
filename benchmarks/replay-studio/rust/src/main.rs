#![allow(dead_code)]
#[path="../../upstream/spline.rs"] mod spline;
#[path="../../upstream/values.rs"] mod values;
use spline::{CameraKeyframe,CameraTrack};
use values::{Point,Row};
use std::time::Instant;
use std::hint::black_box;
fn key(i:u64)->CameraKeyframe {
    CameraKeyframe {
        time_ms:(i*1000+(i*i*17)%700) as u32,
        position:[((i*31%1021) as i64-500) as f64/8.0, 64.0+(i*11%301) as f64/4.0, ((i*73%2047) as i64-1000) as f64/16.0],
        yaw:((i*193%721) as i64-360) as f32,
        pitch:((i*71%221) as i64-110) as f32,
        roll:((i*127%721) as i64-360) as f32,
        fov:((i*19%210) as i64-15) as f32,
    }
}
fn data(n:u64)->(CameraTrack,Vec<Point>) {
    let mut track=CameraTrack::default();
    let mut points=Vec::new();
    for j in (0..n).rev() {
        let k=key(j);
        let p=Point{time_ms:k.time_ms,value:((j*53%4093) as i64-120) as f64/32.0};
        track.insert(k);
        values::insert(&mut points,p);
    }
    values::tidy(&mut points,Row::Speed);
    (track,points)
}
fn query(i:u64,end:u64)->f64 { (i*7919%(end+1)) as f64+(i%4) as f64/4.0 }
fn fixture() {
    let (track,points)=data(97);
    let track: CameraTrack = serde_json::from_str(&serde_json::to_string(&track).unwrap()).unwrap();
    let end=track.keyframes.last().unwrap().time_ms as u64;
    for i in 0..2048u64 {
        let t=query(i,end);
        let p=track.evaluate(t).unwrap();let v=values::evaluate(&points,t).unwrap();
        println!("pose\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",i,p.position.x,p.position.y,p.position.z,f64::from(p.yaw),f64::from(p.pitch),f64::from(p.roll),f64::from(p.fov),v);
    }
    for (i,p) in track.sample_path(333).into_iter().enumerate() {println!("sample\t{i}\t{}\t{}\t{}",p.x,p.y,p.z);}
    for (i,k) in track.keyframes.iter().enumerate() {
        let q=k.rotation();
        println!("quat\t{i}\t{}\t{}\t{}\t{}",f64::from(q.x),f64::from(q.y),f64::from(q.z),f64::from(q.w));
        for (j,(a,b,notch)) in spline::frustum_lines(k).into_iter().enumerate() {
            println!("frustum\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",i*10+j,a.x,a.y,a.z,b.x,b.y,b.z,notch as u8);
        }
    }
    for i in 0..512u64 {
        let v=(i as i64-20) as f64/32.0;
        let steps=((i*13%77) as i64-38) as f64/8.0;
        let speed=Row::Speed.step(v,steps);
        let time=Row::Time.step(v*10000.0,steps);
        println!("step\t{i}\t{speed}\t{time}\t{}\t{}",Row::Speed.label(speed),Row::Time.label(time));
    }
    let mut p=vec![Point{time_ms:90,value:f64::NAN},Point{time_ms:50,value:23.0},Point{time_ms:10,value:0.0},Point{time_ms:50,value:0.9},Point{time_ms:80,value:2.0},Point{time_ms:9,value:f64::INFINITY}];
    values::tidy(&mut p,Row::Speed);
    for (i,x) in p.iter().enumerate(){println!("tidy\t{i}\t{}\t{}",x.time_ms,x.value);}
}
const OPS:u64=500_000;
fn workload(track:&CameraTrack,points:&[Point], n:u64)->f64 {
    let end=track.keyframes.last().unwrap().time_ms as u64;
    let mut sum=0.0;
    for i in 0..n {
        let t=query(i,end);let p=track.evaluate(t).unwrap();let v=values::evaluate(points,t).unwrap();
        sum+=p.position.x+p.position.y+p.position.z+f64::from(p.yaw)+f64::from(p.pitch)+f64::from(p.roll)+f64::from(p.fov)+v;
    }
    black_box(sum)
}
fn bench(){
    let (track,points)=data(513);
    black_box(workload(&track,&points,20_000));
    let start=Instant::now();
    let result=workload(&track,&points,OPS);
    println!("bench\t{}\t{}\t{result}",OPS,start.elapsed().as_nanos());
}
fn main() {match std::env::args().nth(1).as_deref(){Some("bench")=>bench(),_=>fixture()}}
