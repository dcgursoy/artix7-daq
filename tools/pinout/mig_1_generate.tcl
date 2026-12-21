# Step 1 of the DDR3L pin check. Reads mig.prj from make_mig_prj.py and generates the MIG core.
set_param general.maxThreads 2
create_project -force p proj -part xc7a35tftg256-1
create_ip -name mig_7series -vendor xilinx.com -library ip -version 4.2 -module_name mig_7series_0
if {[catch {set_property -dict [list CONFIG.XML_INPUT_FILE [file normalize mig.prj] CONFIG.RESET_BOARD_INTERFACE Custom CONFIG.MIG_DONT_TOUCH_PARAM Custom CONFIG.BOARD_MIG_PARAM Custom] [get_ips mig_7series_0]} e]} { puts "SETFAIL $e" }
if {[catch {generate_target {instantiation_template synthesis} [get_ips mig_7series_0]} e]} { puts "GENFAIL $e" } else { puts "GENOK" }
exit
