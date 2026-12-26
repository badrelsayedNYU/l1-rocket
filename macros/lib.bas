Dim sw As Object
Const W As String = "@W@"
Const DRT As String = "C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2027\templates\Drawing.DRWDOT"
Const FMT As String = "C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2027\lang\english\sheetformat\"
Const BOMT As String = "D:\SOLIDWORKS\lang\english\bom-standard.sldbomtbt"
Dim dr As Object, vsc As Double, nd As Integer
Sub LG(ByVal s As String)
Open W & "\out\build.txt" For Append As #9: Print #9, s: Close #9
End Sub
Function NP() As Object
Dim m As Object
Set m = sw.NewDocument(sw.GetUserPreferenceStringValue(8), 0, 0, 0)
If m Is Nothing Then Set m = sw.NewDocument("C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2027\templates\Part.PRTDOT", 0, 0, 0)
m.ClearSelection2 True
m.Extension.SelectByID2 "Front Plane", "PLANE", 0, 0, 0, False, 0, Nothing, 0
m.Extension.SelectByID2 "Right Plane", "PLANE", 0, 0, 0, True, 0, Nothing, 0
m.InsertAxis2 True
m.FeatureByPositionReverse(0).Name = "RocketAxis"
Set NP = m
End Function
Sub Sk(m As Object, ByVal pl As String)
m.ClearSelection2 True
m.Extension.SelectByID2 pl, "PLANE", 0, 0, 0, False, 0, Nothing, 0
m.SketchManager.InsertSketch True
m.SketchManager.AddToDB = True
End Sub
Sub Draw(m As Object, ByVal s As String)
Dim g As Variant, p() As String, i As Long, n As Long, k As Integer, a() As Double
g = Split(s, "|")
For k = 0 To UBound(g)
  p = Split(g(k), " "): n = UBound(p) \ 2
  If p(0) = "L" Then
    For i = 0 To n - 2
      m.SketchManager.CreateLine Val(p(1 + 2 * i)) / 1000, Val(p(2 + 2 * i)) / 1000, 0, Val(p(3 + 2 * i)) / 1000, Val(p(4 + 2 * i)) / 1000, 0
    Next i
  Else
    ReDim a(3 * n - 1)
    For i = 0 To n - 1
      a(3 * i) = Val(p(1 + 2 * i)) / 1000: a(3 * i + 1) = Val(p(2 + 2 * i)) / 1000: a(3 * i + 2) = 0
    Next i
    m.SketchManager.CreateSpline (a)
  End If
Next k
End Sub
Sub Chk(m As Object, f As Object, ByVal what As String)
If f Is Nothing Then LG "  FAILED " & what
End Sub
Sub Rev(m As Object, ByVal s As String)
Dim f As Object
Sk m, "Front Plane"
m.SketchManager.CreateCenterLine 0, -0.05, 0, 0, 0.45, 0
Draw m, s
m.SketchManager.AddToDB = False
m.SketchManager.InsertSketch True
Set f = m.FeatureManager.FeatureRevolve2(True, True, False, False, False, False, 0, 0, 6.28318530717959, 0, False, False, 0, 0, 0, 0, 0, True, True, True)
Chk m, f, "revolve"
End Sub
Sub Tor(m As Object, ByVal yc As Double, ByVal rr As Double, ByVal rt As Double)
Dim f As Object
Sk m, "Front Plane"
m.SketchManager.CreateCenterLine -0.02, yc / 1000, 0, 0.02, yc / 1000, 0
m.SketchManager.CreateCircleByRadius 0, (yc + rr) / 1000, 0, rt / 1000
m.SketchManager.AddToDB = False
m.SketchManager.InsertSketch True
Set f = m.FeatureManager.FeatureRevolve2(True, True, False, False, False, False, 0, 0, 6.28318530717959, 0, False, False, 0, 0, 0, 0, 0, True, True, True)
Chk m, f, "torus"
End Sub
Sub Prism(m As Object, ByVal s As String, ByVal t As Double)
Dim f As Object
Sk m, "Front Plane"
Draw m, s
m.SketchManager.AddToDB = False
m.SketchManager.InsertSketch True
Set f = m.FeatureManager.FeatureExtrusion3(True, False, False, 6, 0, t / 1000, 0, False, False, False, False, 0, 0, False, False, False, False, True, True, True, 0, 0, False)
Chk m, f, "prism"
End Sub
Sub CylY(m As Object, ByVal x As Double, ByVal r As Double, ByVal h As Double)
Dim f As Object
Sk m, "Top Plane"
m.SketchManager.CreateCircleByRadius x / 1000, 0, 0, r / 1000
m.SketchManager.AddToDB = False
m.SketchManager.InsertSketch True
Set f = m.FeatureManager.FeatureExtrusion3(True, False, False, 0, 0, h / 1000, 0, False, False, False, False, 0, 0, False, False, False, False, True, True, True, 0, 0, False)
Chk m, f, "cylinder"
End Sub
Sub CutAll(m As Object, ByVal both As Boolean, ByVal flip As Boolean)
Dim f As Object
m.SketchManager.AddToDB = False
m.SketchManager.InsertSketch True
Set f = m.FeatureManager.FeatureCut4(Not both, False, flip, 1, IIf(both, 1, 0), 0.01, 0.01, False, False, False, False, 0, 0, False, False, False, False, False, True, True, True, True, False, 0, 0, False, False)
Chk m, f, "cut"
End Sub
Sub Hole(m As Object, ByVal x As Double, ByVal y As Double, ByVal r As Double, ByVal both As Boolean)
' radial hole on the +Z or -Z side only
Sk m, "Front Plane"
m.SketchManager.CreateCircleByRadius x / 1000, y / 1000, 0, r / 1000
CutAll m, both, True
End Sub
Sub HoleX(m As Object, ByVal y As Double, ByVal r As Double)
' radial hole through the -X wall
Sk m, "Right Plane"
m.SketchManager.CreateCircleByRadius 0, y / 1000, 0, r / 1000
CutAll m, False, False
End Sub
Sub HoleY(m As Object, ByVal x As Double, ByVal r As Double)
Sk m, "Top Plane"
m.SketchManager.CreateCircleByRadius x / 1000, 0, 0, r / 1000
CutAll m, True, False
End Sub
Sub Flat(m As Object, ByVal s As String)
' cuts the sketched outline through the part along Z
Sk m, "Front Plane"
Draw m, s
CutAll m, True, False
End Sub
Sub Pat(m As Object, ByVal n As Integer)
' circular pattern of the last feature about the rocket axis
Dim f As Object, g As Object
Set f = m.FeatureByPositionReverse(0)
m.ClearSelection2 True
m.Extension.SelectByID2 "RocketAxis", "AXIS", 0, 0, 0, False, 1, Nothing, 0
f.Select2 True, 4
Set g = m.FeatureManager.FeatureCircularPattern5(n, 6.28318530717959 / n, False, "NULL", False, False, False, False, False, False, 1, 0.1, "NULL", False)
Chk m, g, "pattern"
End Sub
Sub Edges(m As Object, ByVal rmin As Double, ByVal rad As Double)
' rounds the fin edges: every straight edge lying wholly outside radius rmin (mm) and not a tip corner across the thickness
Dim b As Variant, e As Variant, p As Variant, q As Variant, r1 As Double, r2 As Double, n As Integer, f As Object, i As Integer, c As Object
b = m.GetBodies2(0, True)
m.ClearSelection2 True
For Each e In b(0).GetEdges
  Set c = e.GetCurve
  If c.IsLine Then
    If Not e.GetStartVertex Is Nothing Then
      p = e.GetStartVertex.GetPoint: q = e.GetEndVertex.GetPoint
      r1 = Sqr(p(0) ^ 2 + p(2) ^ 2) * 1000: r2 = Sqr(q(0) ^ 2 + q(2) ^ 2) * 1000
      If (r1 > rmin Or r2 > rmin) And Abs(p(1) - q(1)) > 0.0005 Then
        e.Select4 True, Nothing: n = n + 1
      End If
    End If
  End If
Next
LG "  fin edges selected " & n
Set f = m.FeatureManager.FeatureFillet3(195, rad / 1000, 0, 0, 0, 0, 0, (Empty), (Empty), (Empty), (Empty), (Empty), (Empty), (Empty))
Chk m, f, "fillet"
End Sub
Sub Paint(m As Object, v() As Double)
' face colours: a document colour alone stays grey in SW 2027. References are dropped before the part closes, or the macro dies.
Dim b As Variant, f As Object
b = m.GetBodies2(0, True)
Set f = b(0).GetFirstFace
Do While Not f Is Nothing
  f.MaterialPropertyValues = (v)
  Set f = f.GetNextFace
Loop
b = Empty
End Sub
Sub Done(m As Object, ByVal nm As String, ByVal rho As Double, ByVal cr As Integer, ByVal cg As Integer, ByVal cb As Integer, ByVal desc As String)
Dim e As Long, wn As Long, mp As Object, v(8) As Double, vol As Double, c As Variant, b As Variant, ok As Boolean
m.ForceRebuild3 False
Set mp = m.Extension.CreateMassProperty
vol = mp.Volume * 1000000#: c = mp.CenterOfMass
If rho < 0 Then rho = -rho / vol
ok = m.Extension.SetUserPreferenceDouble(7, 0, rho * 1000)
v(0) = cr / 255: v(1) = cg / 255: v(2) = cb / 255: v(3) = 1: v(4) = 1: v(5) = 0.4: v(6) = 0.4: v(7) = 0: v(8) = 0
m.MaterialPropertyValues = (v)
Paint m, v
m.Extension.CustomPropertyManager("").Add3 "Description", 30, Replace(nm, "_", " "), 2
m.Extension.CustomPropertyManager("").Add3 "Source", 30, Split(desc, "|")(0), 2
m.Extension.CustomPropertyManager("").Add3 "Material", 30, Split(desc, "|")(1), 2
m.Extension.CustomPropertyManager("").Add3 "Weight", 30, Format(vol * rho, "0.0") & " g", 2
b = m.GetBodies2(0, True)
m.Extension.SaveAs3 W & "\parts\" & nm & ".SLDPRT", 0, 1, Nothing, Nothing, e, wn
Open W & "\out\part_mass.csv" For Append As #8
Print #8, nm & "," & Format(vol, "0.0000") & "," & Format(rho, "0.00000") & "," & Format(vol * rho, "0.000") & "," & Format(c(0) * 1000, "0.000") & "," & Format(c(1) * 1000, "0.000") & "," & Format(c(2) * 1000, "0.000") & "," & (UBound(b) + 1) & "," & ok & "," & Format(m.Extension.CreateMassProperty.Mass * 1000, "0.000")
Close #8
LG nm & " err=" & e & " bodies=" & (UBound(b) + 1)
b = Empty: Set mp = Nothing
If nm Like "*_F370" Then
  m.Extension.SaveAs3 W & "\out\" & nm & ".STL", 0, 1, Nothing, Nothing, e, wn
End If
sw.CloseDoc m.GetTitle
End Sub
