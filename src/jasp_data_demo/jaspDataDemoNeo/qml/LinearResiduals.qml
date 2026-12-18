import QtQuick
import QtQuick.Layouts
import JASP
import JASP.Controls

Form
{
	id: form
	info: qsTr("Fits a simple linear regression and attaches sparse row-aligned residual/fitted columns back to the active dataset.")

	VariablesForm
	{
		preferredHeight: jaspTheme.smallDefaultVariablesFormHeight
		AvailableVariablesList { name: "allVariablesList" }
		AssignedVariablesList
		{
			name:			"dependent"
			title:			qsTr("Dependent Variable")
			singleVariable:	true
			allowedColumns:	["scale"]
		}
		AssignedVariablesList
		{
			name:			"predictor"
			title:			qsTr("Predictor Variable")
			singleVariable:	true
			allowedColumns:	["scale"]
		}
	}

	Group
	{
		title: qsTr("Attached Columns")
		CheckBox
		{
			id:			saveResidualsCheck
			name:		"saveResiduals"
			label:		qsTr("Attach residuals column")
			checked:	true
			TextField
			{
				name:			"residualsName"
				label:			qsTr("Column name")
				defaultValue:	"Residuals"
				enabled:		saveResidualsCheck.checked
			}
		}
		CheckBox
		{
			id:			saveFittedCheck
			name:		"saveFitted"
			label:		qsTr("Attach fitted values column")
			checked:	false
			TextField
			{
				name:			"fittedName"
				label:			qsTr("Column name")
				defaultValue:	"Fitted"
				enabled:		saveFittedCheck.checked
			}
		}
	}

	Group
	{
		title: qsTr("Dataset Output")
		CheckBox
		{
			name:		"createSummaryDataset"
			label:		qsTr("Export fit summary as linked dataset")
			checked:	false
		}
	}
}
