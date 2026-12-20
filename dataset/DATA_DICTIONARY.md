# Data dictionary

Columns of `KDDTrain+.csv` and `KDDTest+.csv`. Ranges are from `KDDTrain+`.
`NSL-KDD_merged.csv` adds `source_file` (`train` or `test`).
"Model input" marks the 34 features the deployed models use: `num_outbound_cmds` is
constant and six more columns were removed by variance inflation factor (VIF).

| # | Column | Type | Range or values | Model input | Meaning |
| --- | --- | --- | --- | --- | --- |
| 1 | `duration` | integer | 0 to 42908 | yes | Length of the connection in seconds. |
| 2 | `protocol_type` | category | icmp, tcp, udp | yes | Transport protocol of the connection. |
| 3 | `service` | category | 70 values | yes | Network service on the destination (for example http, ftp). |
| 4 | `flag` | category | OTH, REJ, RSTO, RSTOS0, RSTR, S0, S1, S2, S3, SF, SH | no | Status of the connection (for example SF = normal, S0 = no reply). |
| 5 | `src_bytes` | integer | 0 to 1,379,963,888 | yes | Bytes sent from source to destination. |
| 6 | `dst_bytes` | integer | 0 to 1,309,937,401 | yes | Bytes sent from destination to source. |
| 7 | `land` | integer | 0 to 1 | yes | 1 if the connection is from and to the same host and port. |
| 8 | `wrong_fragment` | integer | 0 to 3 | yes | Number of wrong fragments. |
| 9 | `urgent` | integer | 0 to 3 | yes | Number of urgent packets. |
| 10 | `hot` | integer | 0 to 77 | yes | Number of 'hot' indicators (access to system directories, program execution). |
| 11 | `num_failed_logins` | integer | 0 to 5 | yes | Number of failed login attempts. |
| 12 | `logged_in` | integer | 0 to 1 | yes | 1 if the login succeeded. |
| 13 | `num_compromised` | integer | 0 to 7479 | yes | Number of compromised conditions. |
| 14 | `root_shell` | integer | 0 to 1 | yes | 1 if a root shell was obtained. |
| 15 | `su_attempted` | integer | 0 to 2 | yes | Set if a 'su root' command was attempted. |
| 16 | `num_root` | integer | 0 to 7468 | no | Number of root accesses. |
| 17 | `num_file_creations` | integer | 0 to 43 | yes | Number of file creation operations. |
| 18 | `num_shells` | integer | 0 to 2 | yes | Number of shell prompts. |
| 19 | `num_access_files` | integer | 0 to 9 | yes | Number of operations on access control files. |
| 20 | `num_outbound_cmds` | integer | 0 to 0 | no | Outbound commands in an FTP session; always 0 in this dataset. |
| 21 | `is_host_login` | integer | 0 to 1 | yes | 1 if the login belongs to the 'hot' list (root or admin). |
| 22 | `is_guest_login` | integer | 0 to 1 | yes | 1 if the login is a guest login. |
| 23 | `count` | integer | 0 to 511 | yes | Connections to the same host as this one in the past 2 seconds. |
| 24 | `srv_count` | integer | 0 to 511 | yes | Connections to the same service as this one in the past 2 seconds. |
| 25 | `serror_rate` | decimal | 0 to 1 | yes | Fraction of those connections with SYN errors. |
| 26 | `srv_serror_rate` | decimal | 0 to 1 | no | Share of same-service connections (past 2 s) with SYN errors. |
| 27 | `rerror_rate` | decimal | 0 to 1 | yes | Fraction of those connections with REJ errors. |
| 28 | `srv_rerror_rate` | decimal | 0 to 1 | no | Share of same-service connections (past 2 s) with REJ errors. |
| 29 | `same_srv_rate` | decimal | 0 to 1 | yes | Fraction of those connections to the same service. |
| 30 | `diff_srv_rate` | decimal | 0 to 1 | yes | Fraction of those connections to different services. |
| 31 | `srv_diff_host_rate` | decimal | 0 to 1 | yes | Fraction of same-service connections going to different hosts. |
| 32 | `dst_host_count` | integer | 0 to 255 | yes | Connections to the same destination host (past 100 connections). |
| 33 | `dst_host_srv_count` | integer | 0 to 255 | yes | Connections to the same destination host and service (past 100). |
| 34 | `dst_host_same_srv_rate` | decimal | 0 to 1 | no | Share of connections to the same host that use the same service. |
| 35 | `dst_host_diff_srv_rate` | decimal | 0 to 1 | yes | Fraction of connections to the destination host using different services. |
| 36 | `dst_host_same_src_port_rate` | decimal | 0 to 1 | yes | Fraction of connections to the destination host from the same source port. |
| 37 | `dst_host_srv_diff_host_rate` | decimal | 0 to 1 | yes | Fraction of same-service connections going to different hosts. |
| 38 | `dst_host_serror_rate` | decimal | 0 to 1 | yes | Fraction of connections to the destination host with SYN errors. |
| 39 | `dst_host_srv_serror_rate` | decimal | 0 to 1 | no | Share of connections to the same host and service with SYN errors. |
| 40 | `dst_host_rerror_rate` | decimal | 0 to 1 | yes | Fraction of connections to the destination host with REJ errors. |
| 41 | `dst_host_srv_rerror_rate` | decimal | 0 to 1 | yes | Fraction of same-service connections to the destination host with REJ errors. |
| 42 | `class` | category | 23 values | no | Label: `normal` or the attack type. |
| 43 | `difficulty_level` | integer | 0 to 21 | no | Difficulty score from the dataset authors; not a model input. |
