' Part drawings and the assembly drawing (A3, ISO format): views, dimensions picked on model edges, hole and material notes, BOM.
' Reads out\drawings.txt (name|scale|end view|dimensions|notes) written by gen_cad.py and the H100W row of results\motors.csv.
Function Ent(b As Variant, ByVal tok As String) As Object
' "C cx cy cz r" = circular edge, "V x y z" = vertex; mm in part coordinates
Dim p() As String, e As Variant, c As Object, q As Variant, i As Integer
p = Split(Trim(tok), " ")
If p(0) = "C" Then
  For Each e In b(0).GetEdges
    Set c = e.GetCurve
    If c.IsCircle Then
      q = c.CircleParams
      If Abs(q(0) * 1000 - Val(p(1))) < 0.02 And Abs(q(1) * 1000 - Val(p(2))) < 0.02 And Abs(q(2) * 1000 - Val(p(3))) < 0.02 And Abs(q(6) * 1000 - Val(p(4))) < 0.02 Then
        Set Ent = e: Exit Function
      End If
    End If
  Next
Else
  For Each e In b(0).GetVertices
    q = e.GetPoint
    If Abs(q(0) * 1000 - Val(p(1))) < 0.02 And Abs(q(1) * 1000 - Val(p(2))) < 0.02 And Abs(q(2) * 1000 - Val(p(3))) < 0.02 Then
      Set Ent = e: Exit Function
    End If
  Next
End If
LG "  NOT FOUND " & tok
End Function
Function NewSheet(ByVal sc As Double, ByVal a2 As Boolean) As Object
' sc = n for 1:n, below 1 for enlarged views; A3, or A2 for the assembly
Set dr = sw.NewDocument(DRT, IIf(a2, 9, 8), 0, 0)
dr.Extension.SetUserPreferenceInteger 263, 0, 5                         ' MMGS
If dr.Extension.GetUserPreferenceInteger(47, 0) <> 0 Then LG "  units not mm"
dr.SetupSheet5 dr.GetCurrentSheet.GetName, IIf(a2, 9, 8), 12, IIf(sc < 1, 1 / sc, 1), IIf(sc < 1, 1, sc), False, FMT & IIf(a2, "a2", "a3") & " - iso.slddrt", IIf(a2, 0.594, 0.42), IIf(a2, 0.42, 0.297), "Default", True
vsc = 1 / sc
Set NewSheet = dr
End Function
Function View(ByVal path As String, ByVal nm As String, ByVal x As Double, ByVal y As Double, ByVal ang As Double, ByVal mode As Integer) As Object
Dim v As Object
Set v = dr.CreateDrawViewFromModelView3(path, nm, x, y, 0)
If ang <> 0 Then v.Angle = ang
v.ScaleDecimal = vsc
v.SetDisplayMode3 False, mode, False, True
Set View = v
End Function
Sub Note(ByVal s As String, ByVal x As Double, ByVal y As Double)
Dim n As Object
dr.ClearSelection2 True
Set n = dr.InsertNote(Replace(s, "~", vbCrLf))
If Not n Is Nothing Then n.GetAnnotation.SetPosition x, y, 0
End Sub
Sub Dims(v As Object, ve As Object, b As Variant, ByVal spec As String)
' view,type,entity,entity: S = side view, E = end view; H = distance along the sheet's horizontal, D = diameter
Dim g As Variant, p() As String, k As Integer, o As Variant, oe As Variant, nS As Integer, nE As Integer, nH As Integer, t As Object, d As Object, e1 As Object, e2 As Object
If Len(Trim(spec)) = 0 Then Exit Sub
o = v.GetOutline: oe = ve.GetOutline: g = Split(spec, ";")
For k = 0 To UBound(g)
  p = Split(g(k), ",")
  If p(0) = "S" Then Set t = v Else Set t = ve
  dr.ClearSelection2 True
  dr.ActivateView t.Name
  Set e1 = Ent(b, p(2)): Set e2 = Nothing: Set d = Nothing
  If Len(Trim(p(3))) > 0 Then Set e2 = Ent(b, p(3))
  If Not e1 Is Nothing Then t.SelectEntity e1, False
  If Not e2 Is Nothing Then t.SelectEntity e2, True
  If p(1) = "D" Then
    Set d = dr.AddDiameterDimension2(IIf(oe(2) + 0.016 < 0.392, oe(2) + 0.016, 0.392), IIf(nE Mod 2 = 0, oe(3) - 0.009 * (nE \ 2), oe(1) + 0.009 * (nE \ 2)), 0): nE = nE + 1
  ElseIf p(0) = "S" Then
    Set d = dr.AddHorizontalDimension2((o(0) + o(2)) / 2, o(1) - 0.009 - 0.009 * nS, 0): nS = nS + 1
  Else
    Set d = dr.AddHorizontalDimension2((oe(0) + oe(2)) / 2, oe(1) - 0.009 - 0.009 * nH, 0): nH = nH + 1
  End If
  If d Is Nothing Then LG "  NO DIM " & g(k)
Next k
dr.ClearSelection2 True
End Sub
Sub Out(ByVal nm As String)
' the native file carries the drawing number, which the title block shows; the PDF adds the part name
Dim e As Long, wn As Long
nd = nd + 1
dr.GetCurrentSheet.SetScale IIf(vsc > 1, vsc, 1), IIf(vsc > 1, 1, 1 / vsc), False, False   ' set last: SolidWorks rescales the sheet when the first view goes in
dr.ForceRebuild3 False
dr.ViewZoomtofit2
dr.Extension.SaveAs3 W & "\drawings\native\L1R3-" & Format(nd, "00") & ".SLDDRW", 0, 1, Nothing, Nothing, e, wn
dr.Extension.SaveAs3 W & "\drawings\L1R3-" & Format(nd, "00") & "_" & nm & ".pdf", 0, 1, Nothing, Nothing, e, wn
dr.Extension.SaveAs3 W & "\drawings\native\L1R3-" & Format(nd, "00") & ".png", 0, 1, Nothing, Nothing, e, wn
LG nm & " drawing err=" & e
sw.CloseDoc dr.GetTitle
End Sub
Sub PartSheet(f() As String)
Dim pd As Object, e As Long, wn As Long, path As String, v As Object, ve As Object, vi As Object, b As Variant
path = W & "\parts\" & f(0) & ".SLDPRT"
Set pd = sw.OpenDoc6(path, 1, 1, "", e, wn)
NewSheet Val(f(1)), False
Set v = View(path, "*Front", 0.165, 0.195, 1.5707963267949, 1)       ' nose to the left, hidden lines shown
Set ve = View(path, f(2), 0.325, 0.2, 0, 1)
Set vi = View(path, "*Isometric", 0.06, 0.25, 0, 3)
vi.ScaleDecimal = 0.5 * vsc
dr.ForceRebuild3 False
b = pd.GetBodies2(0, True)
Dims v, ve, b, f(3)
b = Empty
Note f(4), 0.02, 0.105
Out f(0)
sw.CloseDoc pd.GetTitle
End Sub
Sub AsmSheet(f() As String)
Dim e As Long, wn As Long, a As Object, x As Object, v As Object, vx As Object, ln As String, p() As String, s As String, bo As Object, t As Object
Set a = sw.OpenDoc6(W & "\Rocket_L1.SLDASM", 2, 1, "", e, wn)
Set x = sw.OpenDoc6(W & "\Rocket_L1_exploded.SLDASM", 2, 1, "", e, wn)
NewSheet Val(f(1)), True
Set v = View(W & "\Rocket_L1.SLDASM", "*Front", 0.165, 0.3, 1.5707963267949, 2)
Set vx = View(W & "\Rocket_L1_exploded.SLDASM", "*Front", 0.2, 0.12, 1.5707963267949, 2)
vx.ScaleDecimal = 1 / 6
dr.ForceRebuild3 False
dr.ClearSelection2 True
dr.ActivateView vx.Name
Set t = vx.InsertBomTable4(False, 0.584, 0.41, 2, 2, "Default", BOMT, False, 0, False)
If t Is Nothing Then
  LG "  NO BOM"
Else
  t.SetColumnCustomProperty 2, "Source"
  t.Text(0, 2) = "SOURCE AND MATERIAL"
  LG "  mass column " & t.InsertColumn2(2, 2, "MASS", 0) & " " & t.SetColumnCustomProperty(2, "Weight")      ' lands before the description
  t.SetColumnWidth 2, 0.02, 0
  LG "  BOM rows " & t.RowCount & " cols " & t.ColumnCount & " h0 " & t.Text(0, 2) & " hl " & t.Text(t.RowCount - 1, 2)
End If
dr.ClearSelection2 True
dr.Extension.SelectByID2 vx.Name, "DRAWINGVIEW", 0, 0, 0, False, 0, Nothing, 0
Set bo = dr.CreateAutoBalloonOptions
bo.Layout = 1
dr.AutoBalloon5 bo
s = f(4)
Open W & "\results\motors.csv" For Input As #6
Do While Not EOF(6)
  Line Input #6, ln
  If Left(ln, 6) = "H100W," Then
    p = Split(ln, ",")
    s = s & "~Liftoff mass " & Format(Val(p(4)), "0") & " g with the H100W, burnout " & Format(Val(p(5)), "0") & " g~CG " & Format(Val(p(7)), "0") & " mm, CP " & Format(Val(p(6)), "0") & " mm from the nose tip~Stability " & Format(Val(p(9)), "0.00") & " calibers at liftoff"
  End If
Loop
Close #6
Note s, 0.02, 0.405
Out "Rocket_L1_assembly"
sw.CloseDoc x.GetTitle
sw.CloseDoc a.GetTitle
End Sub
Sub main()
On Error GoTo fail
Dim ln As String, f() As String
Set sw = Application.SldWorks
sw.SetUserPreferenceToggle 10, False
Open W & "\out\drawings.txt" For Input As #7
Do While Not EOF(7)
  Line Input #7, ln
  If Len(Trim(ln)) > 0 Then
    f = Split(ln, "|")
    If Len("@ONLY@") = 0 Or InStr("@ONLY@", f(0)) > 0 Then
      If f(0) = "Rocket_L1" Then AsmSheet f Else PartSheet f
    Else
      nd = nd + 1
    End If
  End If
Loop
Close #7
LG "drawings done"
Exit Sub
fail:
LG "ERROR " & Err.Number & " " & Err.Description
End Sub
