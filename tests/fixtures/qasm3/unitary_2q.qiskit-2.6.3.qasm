OPENQASM 3.0;
include "stdgates.inc";
gate unitary _gate_q_0, _gate_q_1 {
  U(pi/2, pi/2, pi/2) _gate_q_0;
  U(pi/4, -pi/2, 0) _gate_q_1;
  cx _gate_q_0, _gate_q_1;
  U(pi/2, -pi/2, pi/2) _gate_q_0;
  U(pi/3, -0.6154797086703874, -0.6154797086703869) _gate_q_1;
  cx _gate_q_0, _gate_q_1;
  U(pi/4, -pi, pi/2) _gate_q_0;
  U(pi/3, 2.5261129449194053, -0.6154797086703869) _gate_q_1;
  cx _gate_q_0, _gate_q_1;
  U(pi/2, pi/4, -pi/2) _gate_q_0;
  U(pi/2, pi/2, -pi) _gate_q_1;
}
bit[2] c;
qubit[2] q;
unitary q[0], q[1];
c[0] = measure q[0];
c[1] = measure q[1];
