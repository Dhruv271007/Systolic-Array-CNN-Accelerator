# Shared tail for the wave_*.do scripts.
# Runs the simulation, then (only when the SHOTDIR/SHOTTAG environment
# variables are set) saves a screenshot of the undocked, maximised
# Transcript window and of the undocked, maximised Wave window, and quits.
# Optional Tcl variables set by the caller:
#   zoomrange  {start end}  -> wave zoom range instead of zoom full
#   nowave     1            -> only the transcript screenshot
# Interactive use: just "do wave_xxx.do" in ModelSim - no screenshots taken.
proc do_zoom {} {
  if {[info exists ::zoomrange]} {
    wave zoom range [lindex $::zoomrange 0] [lindex $::zoomrange 1]
  } else {
    wave zoom full
  }
}
# undock pane $v, maximise it, give it a unique title, screenshot it
proc snap {v out delay} {
  catch {view -undock $v}
  update
  set w .main_pane.$v
  set title "[string totitle $v] - $::tag"
  catch {wm title $w $title}
  catch {wm state $w zoomed}
  update
  if {$v eq "wave"} { catch {do_zoom} }
  if {$v eq "transcript"} { catch {.main_pane.transcript.interior.cs.body.t see end} }
  update
  exec powershell -ExecutionPolicy Bypass -File shot.ps1 -Title $title -Out $out -Delay $delay >& shot_$v.log &
}
run -all
catch {do_zoom}
update
if {[info exists ::env(SHOTDIR)]} {
  set ::tag $::env(SHOTTAG)
  after 500 {
    snap transcript "$::env(SHOTDIR)/${::tag}_transcript.png" 2000
    if {[info exists ::nowave]} {
      after 7000 {quit -f}
    } else {
      after 7000 {
        catch {view -dock transcript}
        snap wave "$::env(SHOTDIR)/${::tag}_waveform.png" 2500
        after 8000 {quit -f}
      }
    }
  }
}
