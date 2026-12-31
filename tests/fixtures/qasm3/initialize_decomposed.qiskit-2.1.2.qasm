OPENQASM 3.0;
include "stdgates.inc";
gate unitary _gate_q_0 {
  U(pi/2, 0, 0) _gate_q_0;
}
gate multiplexer_dg _gate_q_0 {
  unitary _gate_q_0;
}
gate unitary_0 _gate_q_0 {
  U(pi/2, pi/2, pi) _gate_q_0;
}
gate unitary_1 _gate_q_0 {
  U(pi/2, 3*pi/2, pi/2) _gate_q_0;
}
gate multiplexer_dg_0 _gate_q_0, _gate_q_1 {
  unitary_0 _gate_q_0;
  cx _gate_q_1, _gate_q_0;
  unitary_1 _gate_q_0;
}
gate isometry_to_uncompute_dg _gate_q_0, _gate_q_1 {
  multiplexer_dg _gate_q_1;
  multiplexer_dg_0 _gate_q_0, _gate_q_1;
}
gate state_preparation(_gate_p_0, _gate_p_1, _gate_p_2, _gate_p_3) _gate_q_0, _gate_q_1 {
  isometry_to_uncompute_dg _gate_q_0, _gate_q_1;
}
bit[2] c;
qubit[2] q;
reset q[0];
reset q[1];
state_preparation(0.7071067811865475, 0, 0, 0.7071067811865475) q[0], q[1];
c[0] = measure q[0];
c[1] = measure q[1];
