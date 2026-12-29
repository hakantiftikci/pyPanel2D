! ______________________ GEOMETRY ______________________
subroutine panelGeometry(x1,z1,x2,z2,e1,e2,mp,L)
	implicit none
	real*8, intent(in) :: x1,z1,x2,z2
	real*8, intent(out) :: e1(2),e2(2),mp(2),L

	e1(1) = x2-x1
	e1(2) = z2-z1

	L = sqrt(e1(1)**2+e1(2)**2)

	e1 = e1/L

	!e2 = (/ -e1(2), e1(1) /)
	e2(1) = -e1(2)
	e2(2) = e1(1)

	!mp = (/ (x1+x2)/2.0, (z1+z2)/2.0 /)
	mp(1) = (x1+x2)/2.0
	mp(2) = (z1+z2)/2.0
end subroutine panelGeometry

