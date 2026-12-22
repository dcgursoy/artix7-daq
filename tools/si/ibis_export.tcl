create_project -in_memory -part xc7a35tftg256-1
set_property design_mode PinPlanning [current_fileset]
open_io_design -name io_1
proc add {name dir ball std props} {
  create_port -direction $dir $name
  set p [get_ports $name]
  set_property PACKAGE_PIN $ball $p
  set_property IOSTANDARD $std $p
  foreach {k v} $props { set_property $k $v $p }
}
add dq_board  INOUT L4 SSTL135 {SLEW FAST IN_TERM UNTUNED_SPLIT_50}
add dq_t40    INOUT M5 SSTL135 {SLEW FAST IN_TERM UNTUNED_SPLIT_40}
add dq_t60    INOUT M1 SSTL135 {SLEW FAST IN_TERM UNTUNED_SPLIT_60}
add dq_slow   INOUT P4 SSTL135 {SLEW SLOW IN_TERM UNTUNED_SPLIT_50}
add ca_fast   OUT   C3 SSTL135 {SLEW FAST}
add ca_slow   OUT   B5 SSTL135 {SLEW SLOW}
add txc_f12   OUT   T14 LVCMOS33 {SLEW FAST DRIVE 12}
add txc_f8    OUT   T15 LVCMOS33 {SLEW FAST DRIVE 8}
add txc_f16   OUT   P15 LVCMOS33 {SLEW FAST DRIVE 16}
add txc_f4    OUT   P16 LVCMOS33 {SLEW FAST DRIVE 4}
add txc_s12   OUT   R15 LVCMOS33 {SLEW SLOW DRIVE 12}
add txc_s16   OUT   R16 LVCMOS33 {SLEW SLOW DRIVE 16}
write_ibis -force board.ibs
puts "IBIS DONE"
exit
