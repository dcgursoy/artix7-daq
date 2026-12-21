# Step 2 of the DDR3L pin check. Builds and places MIG's example design. RESULT PLACED means the pins are legal.
set_param general.maxThreads 3
open_project proj/p.xpr
generate_target {example} [get_ips mig_7series_0]
open_example_project -force -in_process -dir ex [get_ips mig_7series_0]
set_property generate_synth_checkpoint false [get_files mig_7series_0.xci]
puts "STAGE synth"
if {[catch {synth_design -top example_top -part xc7a35tftg256-1 -directive RuntimeOptimized} e]} { puts "RESULT SYNTHFAIL $e"; exit }
write_checkpoint -force synth.dcp
if {[catch {opt_design -directive RuntimeOptimized} e]} { puts "RESULT OPTFAIL $e"; exit }
puts "STAGE place"
if {[catch {place_design -directive Quick} e]} { puts "RESULT PLACEFAIL $e"; report_drc -file drc.rpt; exit }
write_checkpoint -force placed.dcp
report_io -file io.rpt
report_drc -file drc.rpt
puts "RESULT PLACED"
exit
