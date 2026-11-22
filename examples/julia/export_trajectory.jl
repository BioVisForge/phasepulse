# Export a trajectory from Julia for PhasePulse, using only Julia Base (no packages).
#
# Any Julia simulation (e.g. a DifferentialEquations.jl solution `sol` with `sol.t` and `sol.u`)
# can be written the same way: one row per sample, a trajectory id, time, then state columns.
# Here the samples are a closed-form damped oscillation, so no solver is involved.
#
# Usage: julia export_trajectory.jl output.csv
out = length(ARGS) >= 1 ? ARGS[1] : "julia_trajectory.csv"
ts = [0.25 * k for k in 0:80]
open(out, "w") do io
    println(io, "trajectory,time,x,v")
    for t in ts
        x = exp(-0.1t) * cos(t)
        v = -0.1exp(-0.1t) * cos(t) - exp(-0.1t) * sin(t)
        println(io, "julia_damped,", repr(t), ",", repr(x), ",", repr(v))
    end
end
println(out)
