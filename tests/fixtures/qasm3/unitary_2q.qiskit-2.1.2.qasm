OPENQASM 3.0;
include "stdgates.inc";
gate unitary _gate_q_0, _gate_q_1 {
  U(pi/2, -pi/2, -pi/2) _gate_q_0;
  U(1.6719020266110614, -pi/2, -pi) _gate_q_1;
  cx _gate_q_0, _gate_q_1;
  U(pi/2, -pi/2, -pi/2) _gate_q_0;
  U(1.5809840807701345, -3.040999798350607, -0.10059285523918593) _gate_q_1;
  cx _gate_q_0, _gate_q_1;
  U(pi/4, 0, -pi/2) _gate_q_0;
  U(1.6713839441184557, 0.01023951313391791, -1.4691752037207917) _gate_q_1;
  cx _gate_q_0, _gate_q_1;
  U(pi/2, -3*pi/4, -pi/2) _gate_q_0;
  U(pi/2, 0.8865038632136129, 0) _gate_q_1;
}
bit[2] c;
qubit[2] q;
unitary q[0], q[1];
c[0] = measure q[0];
c[1] = measure q[1];
