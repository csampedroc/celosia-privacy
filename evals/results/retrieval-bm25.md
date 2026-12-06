# Retrieval evaluation (BM25 + mapping bonus)

- Cases: 30
- Mean recall@4: 1.00 (target ≥ 0.8)
- Mean recall@4 with BM25 alone, no mapping bonus: 0.75
- Chunks in the requested language: 100%

| Case | Recall@4 | Same language |
|---|---|---|
| disk_encryption fail windows es | 1.00 | yes |
| disk_encryption fail windows en | 1.00 | yes |
| disk_encryption fail macos es | 1.00 | yes |
| disk_encryption fail macos en | 1.00 | yes |
| disk_encryption fail linux es | 1.00 | yes |
| disk_encryption fail linux en | 1.00 | yes |
| firewall_enabled fail windows es | 1.00 | yes |
| firewall_enabled fail windows en | 1.00 | yes |
| firewall_enabled fail macos es | 1.00 | yes |
| firewall_enabled fail macos en | 1.00 | yes |
| firewall_enabled fail linux es | 1.00 | yes |
| firewall_enabled fail linux en | 1.00 | yes |
| screen_lock fail windows es | 1.00 | yes |
| screen_lock fail windows en | 1.00 | yes |
| screen_lock fail macos es | 1.00 | yes |
| screen_lock fail macos en | 1.00 | yes |
| screen_lock fail linux es | 1.00 | yes |
| screen_lock fail linux en | 1.00 | yes |
| disk_encryption unknown windows es needs_admin | 1.00 | yes |
| disk_encryption unknown windows en needs_admin | 1.00 | yes |
| disk_encryption unknown linux es root_not_on_block_device | 1.00 | yes |
| disk_encryption unknown linux en root_not_on_block_device | 1.00 | yes |
| firewall_enabled unknown linux es command_not_found | 1.00 | yes |
| firewall_enabled unknown linux en command_not_found | 1.00 | yes |
| firewall_enabled unknown macos es unexpected_output | 1.00 | yes |
| firewall_enabled unknown macos en unexpected_output | 1.00 | yes |
| screen_lock unknown linux es unsupported_desktop | 1.00 | yes |
| screen_lock unknown linux en unsupported_desktop | 1.00 | yes |
| screen_lock unknown windows es no_lock_setting_found | 1.00 | yes |
| screen_lock unknown windows en no_lock_setting_found | 1.00 | yes |
