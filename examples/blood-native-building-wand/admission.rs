use horizon_mod_package::{Package,Content,index::native::Bundle};
use std::path::Path;
fn main()->Result<(),String>{
  let name=std::env::args().nth(1).ok_or("archive argument missing")?;
  let path=Path::new(&name);
  let package=Package::read(path)?;
  let bundle=Bundle::read(path)?;
  let content=Content::read(path,&package.manifest)?;
  assert!(package.is_native());
  let files=bundle.files.keys().map(String::as_str).collect::<Vec<_>>();
  assert!(files.contains(&"Cargo.toml")&&files.contains(&"src/lib.rs"));
  assert!(!files.iter().any(|f|f.ends_with(".blood")||*f=="build.rs"));
  assert_eq!(content.files.len(),8);assert_eq!(content.items.len(),1);assert_eq!(content.creative_tabs.len(),1);
  println!("Package::read + native Bundle::read + Content::read PASS: {} files={}, content files={}, items={}, creative tabs={}",bundle.manifest.id,files.len(),content.files.len(),content.items.len(),content.creative_tabs.len());
  println!("files={files:?}");
  Ok(())
}
