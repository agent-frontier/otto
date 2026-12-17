use otto_components::{RuntimePack, components};
use std::{fs, io, path::Path, process::Command, time::Duration};

#[test]
fn missing_and_mismatched_packs_are_rejected_before_loading() {
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path();
    assert_eq!(
        RuntimePack::load(path).unwrap_err().kind(),
        io::ErrorKind::NotFound
    );
    let native = path.join("package/prebuilds/linux-x64");
    fs::create_dir_all(&native).unwrap();
    fs::write(native.join("runtime.node"), b"wrong release").unwrap();
    assert_eq!(
        RuntimePack::load(path).unwrap_err().kind(),
        io::ErrorKind::InvalidData
    );
}

#[tokio::test]
async fn real_in_process_ping_without_login_or_global_cli() {
    // Keep the embedded runtime away from the developer's account, environment and working directory.
    let home = tempfile::tempdir().unwrap();
    if std::env::var_os("OTTO_ISOLATED_PROBE").is_none() {
        let status = Command::new(std::env::current_exe().unwrap())
            .args([
                "--exact",
                "real_in_process_ping_without_login_or_global_cli",
            ])
            .env_clear()
            .env("HOME", home.path())
            .env("PATH", "/usr/bin:/bin")
            .env("OTTO_ISOLATED_PROBE", "1")
            .current_dir(home.path())
            .status()
            .unwrap();
        assert!(status.success(), "isolated SDK host exited with {status}");
        return;
    }
    let cache = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../build/components");
    let path = components().unwrap().copilot.directory(&cache);
    let pack = RuntimePack::load(&path).expect("run `cargo xtask prepare sdk` first");
    tokio::time::timeout(Duration::from_secs(30), otto_sdk::ping(&pack, home.path()))
        .await
        .expect("native host timed out")
        .expect("native host failed the offline ping");
}
