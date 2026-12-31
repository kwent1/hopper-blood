use std::{env, fs, path::Path, process::ExitCode};
fn main() -> ExitCode {
  let a: Vec<_> = env::args().collect();
  let r = (|| -> Result<String, String> {
    let l = hopper_core::library::Library::load(Path::new(&a[1]))?;
    let data = fs::read(&a[2]).map_err(|e|e.to_string())?;
    let report = hopper_core::check_for(&l, &a[3], Some(&data), a.get(4).map(String::as_str) == Some("--private")).map_err(|e|e.0)?;
    serde_json::to_string(&report).map_err(|e|e.to_string())
  })();
  match r {
    Ok(s) => { println!("{s}"); ExitCode::SUCCESS },
    Err(e) => { eprintln!("{e}"); ExitCode::FAILURE }
  }
}
