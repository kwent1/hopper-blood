#![allow(dead_code, unused_parens, unused_braces)]
#[path="../upstream/shape.rs"] mod original;
mod shape_patched;
mod wand_logic_generated;
use std::io::{Write, BufWriter};
const N:u64=10_003;
fn fixture(i:u64)->([i32;3],[i32;3],u64,u64) {
    match i {
        0=>([0;3],[0;3],0,1),
        1=>([i32::MIN;3],[i32::MAX;3],3,1),
        2=>([i32::MIN;3],[i32::MAX;3],2,1),
        3=>([i32::MIN,-2,-3],[i32::MAX,2,1],1,0),
        4=>([0;3],[49,19,49],3,1),
        5=>([0;3],[49,19,50],3,1),
        6=>([i32::MAX;3],[i32::MIN;3],0,1),
        7=>([i32::MAX-2,0,0],[i32::MAX,2,-2],0,1),
        8=>([i32::MIN+2,0,0],[i32::MIN,-2,2],0,0),
        11=>([i32::MAX-1,0,0],[i32::MAX,0,0],0,1),
        12=>([i32::MIN+1,0,0],[i32::MIN,0,0],0,1),
        _=>{
            let a=[(i*17%601) as i32-300,(i*31%201) as i32-100,(i*47%601) as i32-300];
            let b=[a[0]+(i*7%9) as i32-4,a[1]+(i*11%9) as i32-4,a[2]+(i*13%9) as i32-4];
            (a,b,i%4,(i/4)%2)
        }
    }
}
// Exact original plan.rs in_range expression; full unchanged/patched SDK tests compile plan.rs itself.
fn original_range(eye:[f64;3],pos:[i32;3],max_distance:u32)->bool {
    let d:f64=(0..3).map(|i| {let c=f64::from(pos[i])+0.5-eye[i];c*c}).sum();
    d<=f64::from(max_distance)*f64::from(max_distance)
}
fn run<W:Write>(i:u64, mut w:W) -> std::io::Result<(usize,u64)> {
    let (a,b,m,p)=fixture(i);
    let orig=original::Shape::new(original::Mode::from_code(m as i32).unwrap(),a,b,original::Plane::from_code(p as i32));
    let patched=shape_patched::Shape::new(shape_patched::Mode::from_code(m as i32).unwrap(),a,b,shape_patched::Plane::from_code(p as i32));
    let len=orig.len();assert_eq!(len,patched.len());let axes=orig.axes();assert_eq!(axes,patched.axes());let dims=orig.dims();assert_eq!(dims,patched.dims());
    write!(w,"H\t{i}\t{len}\t{}",axes.len())?;
    for k in &axes{write!(w,"\t{k}")?}for k in &dims{write!(w,"\t{k}")?}
    let delta=(i*3%21) as i32-10;let max=(i*7%32) as u32;
    for axis in 0..4 {
        let orig=orig.resized(axis,delta,max).b;let pat=patched.resized(axis,delta,max).b;assert_eq!(orig,pat);
        for k in orig{write!(w,"\t{k}")?}
    }
    writeln!(w)?;
    let orig=orig.positions();let pat=patched.positions();assert_eq!(orig,pat);
    let eye=[f64::from(a[0])+0.25,f64::from(a[1])-0.5,f64::from(a[2])+1.75];let dist=(i*3%12) as u32;
    for (j,pos) in orig.iter().enumerate(){
        let r=original_range(eye,*pos,dist);assert_eq!(r,wand_logic_generated::in_range(eye,pos.map(i64::from),u64::from(dist)));
        writeln!(w,"P\t{i}\t{j}\t{}\t{}\t{}\t{}",pos[0],pos[1],pos[2],u8::from(r))?;
    }
    Ok((orig.len(),len))
}
fn main()->std::io::Result<()>{let mut w=BufWriter::new(std::io::stdout().lock());for i in 0..N{run(i,&mut w)?;}w.flush()}
#[test] fn exact_all_shape_points_and_boundaries(){for i in 0..N{run(i,std::io::sink()).unwrap();}}
