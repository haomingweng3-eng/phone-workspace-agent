# Dedicated root-owned bubblewrap for the local Orca test VM only.
# Kernel confinement inside bwrap remains provided by SRT namespaces/seccomp.
abi <abi/5.0>,
include <tunables/global>
profile orca-srt-bwrap /opt/orca-srt/bin/bwrap flags=(unconfined) {
  userns,
}
