//! Native Copilot runtime host. The worker never gets a client or credentials.
#![forbid(unsafe_code)]

use copilot_sdk::{
    Client, ClientMode, ClientOptions, InProcessRuntimeOptions, OwnedRuntimeOptions,
    RuntimeConnection,
};
use otto_components::RuntimePack;
use std::path::Path;

pub fn offline_options(pack: &RuntimePack, state: &Path) -> ClientOptions {
    let runtime = InProcessRuntimeOptions {
        owned: OwnedRuntimeOptions::new().with_base_directory(state),
        runtime_library_path: Some(pack.library().to_owned()),
        ..Default::default()
    };
    ClientOptions::new(ClientMode::Empty)
        .with_runtime(RuntimeConnection::InProcess(runtime))
        .with_github(|github| github.with_use_logged_in_user(false))
        .with_observability(|options| options.with_disable_client_telemetry(true))
}

pub async fn ping(pack: &RuntimePack, state: &Path) -> Result<(), Box<dyn std::error::Error>> {
    let client = Client::start(offline_options(pack, state)).await?;
    let reply = client.ping(Some("otto")).await;
    client.stop().await?;
    let pong = reply?;
    if pong.message != "pong: otto" || pong.timestamp.is_empty() {
        return Err("Unexpected Copilot runtime response".into());
    }
    Ok(())
}
